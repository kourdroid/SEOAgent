package streams

import (
	"context"
	"fmt"
	"log"
	"strings"
	"time"

	"github.com/redis/go-redis/v9"
)

const (
	defaultBatchSize = 10
	defaultBlockTime = 2 * time.Second
	maxRetryCount    = 3 // After 3 failed deliveries, route to DLQ
)

// Consumer defines the common contract for Redis Streams consumers
type Consumer struct {
	Client     *redis.Client
	StreamName string
	GroupName  string
	ConsumerID string
	BatchSize  int64
	BlockTime  time.Duration
}

// NewConsumer creates and initializes a new consumer, creating the group if needed.
func NewConsumer(client *redis.Client, stream, group, consumer string) *Consumer {
	err := client.XGroupCreateMkStream(context.Background(), stream, group, "0").Err()
	if err != nil && !strings.Contains(err.Error(), "BUSYGROUP") {
		// F-10 (Medium): Use strings.Contains instead of fragile exact-string match
		log.Printf("Warning: Failed to create consumer group %q for stream %q: %v\n", group, stream, err)
	}

	return &Consumer{
		Client:     client,
		StreamName: stream,
		GroupName:  group,
		ConsumerID: consumer,
		BatchSize:  defaultBatchSize,
		BlockTime:  defaultBlockTime,
	}
}

// dlqStreamName returns the Dead Letter Queue stream name for this consumer's stream.
func (c *Consumer) dlqStreamName() string {
	return c.StreamName + ":dlq"
}

// Consume starts consuming messages and passes them to the handler func.
// F-10: XAck errors are now handled. Failed messages exceeding maxRetryCount are routed to DLQ.
func (c *Consumer) Consume(ctx context.Context, handler func(redis.XMessage) error) error {
	for {
		select {
		case <-ctx.Done():
			return ctx.Err()
		default:
			streams, err := c.Client.XReadGroup(ctx, &redis.XReadGroupArgs{
				Group:    c.GroupName,
				Consumer: c.ConsumerID,
				Streams:  []string{c.StreamName, ">"},
				Count:    c.BatchSize,
				Block:    c.BlockTime,
			}).Result()

			if err != nil {
				if err == redis.Nil {
					continue // Block timeout — no new messages, loop again
				}
				log.Printf("[consumer:%s] XReadGroup error: %v\n", c.ConsumerID, err)
				time.Sleep(1 * time.Second)
				continue
			}

			for _, stream := range streams {
				for _, msg := range stream.Messages {
					c.processMessage(ctx, msg, handler)
				}
			}
		}
	}
}

// processMessage handles a single message: invokes the handler, acks on success,
// or routes to DLQ after maxRetryCount failures.
func (c *Consumer) processMessage(ctx context.Context, msg redis.XMessage, handler func(redis.XMessage) error) {
	if err := handler(msg); err != nil {
		log.Printf("[consumer:%s] Handler error for message %s: %v\n", c.ConsumerID, msg.ID, err)

		// Check delivery count — Redis XPENDING includes this metadata
		pendingResult, pendErr := c.Client.XPendingExt(ctx, &redis.XPendingExtArgs{
			Stream:   c.StreamName,
			Group:    c.GroupName,
			Start:    "-",
			End:      "+",
			Count:    1,
			Consumer: c.ConsumerID,
		}).Result()

		if pendErr == nil && len(pendingResult) > 0 && pendingResult[0].RetryCount >= maxRetryCount {
			c.routeToDLQ(ctx, msg)
		}
		// Otherwise: leave in PEL for re-delivery by XAUTOCLAIM sweep
		return
	}

	// F-10: Handle XAck errors — don't silently discard
	if err := c.Client.XAck(ctx, c.StreamName, c.GroupName, msg.ID).Err(); err != nil {
		log.Printf("[consumer:%s] XAck failed for message %s: %v — message may be reprocessed\n",
			c.ConsumerID, msg.ID, err)
		// Idempotent handler design is responsible for handling duplicate delivery
	}
}

// routeToDLQ moves a poisoned message to the Dead Letter Queue stream for manual inspection.
func (c *Consumer) routeToDLQ(ctx context.Context, msg redis.XMessage) {
	dlqEntry := map[string]interface{}{
		"original_stream": c.StreamName,
		"original_id":     msg.ID,
		"error":           fmt.Sprintf("exceeded %d retries", maxRetryCount),
	}
	for k, v := range msg.Values {
		dlqEntry[k] = v
	}

	if err := c.Client.XAdd(ctx, &redis.XAddArgs{
		Stream: c.dlqStreamName(),
		Values: dlqEntry,
	}).Err(); err != nil {
		log.Printf("[consumer:%s] Failed to write message %s to DLQ: %v\n", c.ConsumerID, msg.ID, err)
		return
	}

	// Ack the original to remove from PEL after DLQ write succeeds
	if err := c.Client.XAck(ctx, c.StreamName, c.GroupName, msg.ID).Err(); err != nil {
		log.Printf("[consumer:%s] Warning: DLQ'd message %s could not be acked from PEL: %v\n",
			c.ConsumerID, msg.ID, err)
	}

	log.Printf("[consumer:%s] Message %s routed to %s\n", c.ConsumerID, msg.ID, c.dlqStreamName())
}
