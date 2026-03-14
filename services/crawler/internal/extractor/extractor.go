package extractor

import (
	"encoding/json"
	"io"
	"net/url"
	"strings"

	"github.com/PuerkitoBio/goquery"
)

// HTag represents a heading tag (H1-H6)
type HTag struct {
	Level int    `json:"level"`
	Text  string `json:"text"`
}

// PageMetadata contains extracted information from an HTML document
type PageMetadata struct {
	TitleTag        string   `json:"title_tag"`
	MetaDescription string   `json:"meta_description"`
	HTags           []HTag   `json:"h_tags"`
	WordCount       int      `json:"word_count"`
	InternalLinks   []string `json:"internal_links"`
	ExternalLinks   []string `json:"external_links"`
}

// ExtractMetadata parses an HTML stream and returns extracted PageMetadata
func ExtractMetadata(body io.Reader, baseURL string) (*PageMetadata, error) {
	doc, err := goquery.NewDocumentFromReader(body)
	if err != nil {
		return nil, err
	}

	baseParsed, err := url.Parse(baseURL)
	if err != nil {
		return nil, err
	}

	meta := &PageMetadata{
		HTags:         []HTag{},
		InternalLinks: []string{},
		ExternalLinks: []string{},
	}

	// 1. Title
	meta.TitleTag = strings.TrimSpace(doc.Find("title").First().Text())

	// 2. Meta Description
	meta.MetaDescription = ""
	doc.Find("meta[name='description']").Each(func(i int, s *goquery.Selection) {
		if content, exists := s.Attr("content"); exists {
			meta.MetaDescription = strings.TrimSpace(content)
		}
	})

	// 3. H-Tags
	for i := 1; i <= 6; i++ {
		selector := "h" + string(rune('0'+i))
		doc.Find(selector).Each(func(idx int, s *goquery.Selection) {
			text := strings.TrimSpace(s.Text())
			if text != "" {
				meta.HTags = append(meta.HTags, HTag{
					Level: i,
					Text:  text,
				})
			}
		})
	}

	// 4. Word Count
	// A naive approximation: strip all tags, extract text from body, split by whitespace.
	bodyText := doc.Find("body").Text()
	words := strings.Fields(bodyText)
	meta.WordCount = len(words)

	// 5. Links
	internalMap := make(map[string]bool)
	externalMap := make(map[string]bool)

	doc.Find("a[href]").Each(func(i int, s *goquery.Selection) {
		href, exists := s.Attr("href")
		if !exists {
			return
		}

		linkURL, err := url.Parse(href)
		if err != nil || linkURL.Scheme == "javascript" || linkURL.Scheme == "mailto" || linkURL.Scheme == "tel" {
			return
		}

		// Resolve relative URLs using base URL
		resolvedURL := baseParsed.ResolveReference(linkURL)
		
		// Remove fragment
		resolvedURL.Fragment = ""
		canonicalURL := resolvedURL.String()

		if resolvedURL.Host == baseParsed.Host {
			internalMap[canonicalURL] = true
		} else if resolvedURL.Host != "" {
			externalMap[canonicalURL] = true
		}
	})

	for link := range internalMap {
		meta.InternalLinks = append(meta.InternalLinks, link)
	}
	for link := range externalMap {
		meta.ExternalLinks = append(meta.ExternalLinks, link)
	}

	return meta, nil
}

// Ensure HTags can be serialized to JSONB easily
func (h HTag) MarshalJSON() ([]byte, error) {
	type Alias HTag
	return json.Marshal(&struct {
		Alias
	}{
		Alias: (Alias)(h),
	})
}
