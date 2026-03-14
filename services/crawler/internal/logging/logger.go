package logging

import (
	"context"
	"os"

	"go.uber.org/zap"
	"go.uber.org/zap/zapcore"
)

type contextKey string

const (
	TenantIDKey  contextKey = "tenant_id"
	RequestIDKey contextKey = "request_id"
)

var Logger *zap.Logger

func InitLogger() {
	config := zap.NewProductionEncoderConfig()
	config.TimeKey = "timestamp"
	config.EncodeTime = zapcore.ISO8601TimeEncoder

	core := zapcore.NewCore(
		zapcore.NewJSONEncoder(config),
		zapcore.Lock(os.Stdout),
		zap.InfoLevel,
	)

	Logger = zap.New(core)
}

// WithContext returns a logger with tenant and request IDs attached if present
func WithContext(ctx context.Context) *zap.Logger {
	if Logger == nil {
		InitLogger()
	}

	logger := Logger

	if tenantID, ok := ctx.Value(TenantIDKey).(string); ok {
		logger = logger.With(zap.String("tenant_id", tenantID))
	} else {
		logger = logger.With(zap.String("tenant_id", "SYSTEM"))
	}

	if reqID, ok := ctx.Value(RequestIDKey).(string); ok {
		logger = logger.With(zap.String("request_id", reqID))
	}

	return logger
}
