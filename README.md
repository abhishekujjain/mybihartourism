# Explore Bihar — Bihar Travel Guide

[Visit the live website](https://www.mybihartourism.space/)

Explore Bihar is an independent travel guide to Bihar, India, with destination pages, themed tourism circuits, food, crafts and festivals. It is not an official government tourism website.

- [13 best places to visit in Bihar](https://www.mybihartourism.space/places-to-visit-in-bihar.html)
- [Buddhist circuit](https://www.mybihartourism.space/circuit-buddhist.html)
- [Bihar food guide](https://www.mybihartourism.space/experience-taste.html)

## Development

This is a static HTML/CSS site hosted with GitHub Pages. From the repository root:

```sh
python3 -m http.server 8000
# Open http://localhost:8000/
python3 .github/scripts/check_seo.py
```

The SEO check uses only the Python standard library. It validates the sitemap, robots sitemap reference, metadata, JSON-LD syntax, and internal navigation. It does not contact Google.

## SEO landing pages

- Homepage: Bihar tourism, Bihar travel guide and Explore Bihar / MyBihar brand searches.
- Places guide: best places to visit in Bihar, best place to visit in Bihar, Bihar tourist places, short itineraries and best time to visit.
- Travel blog: [Patna Sahib 360th Prakash Parv 2027](https://www.mybihartourism.space/patna-sahib-360th-prakash-parv-2027.html), including the Gurpurab dates, Nagar Kirtan, accommodation and pilgrimage planning. Review the article, visible dates, Event structured data and sitemap together if the Takhat revises its programme.

The two pages serve complementary purposes rather than duplicating guides. Keep titles, social metadata, visible headings and the structured destination lists aligned; the SEO checker verifies these relationships. In Google Search Console, compare query-level impressions and clicks for each canonical URL.

## Search indexing checklist

After merging and deploying changes:

1. Check that the HTTPS homepage, robots.txt and sitemap.xml load on the custom domain. The non-www domain should redirect to the www domain; keep the CNAME and canonical host aligned.
2. Verify ownership of the domain in [Google Search Console](https://search.google.com/search-console) using a DNS TXT record, or verify the exact HTTPS www URL-prefix property.
3. Submit [sitemap.xml](https://www.mybihartourism.space/sitemap.xml) in the Sitemaps report. Check for a successful read and discovered URLs.
4. Inspect the homepage and the travel guide with URL Inspection; run Test Live URL, compare Google's selected canonical to the declared canonical, then request indexing if eligible.
5. Monitor Page indexing, including excluded URLs and their reasons, and Performance (queries, impressions, clicks). A site: query is only a quick diagnostic; Search Console is authoritative for your property.
6. Review page experience using [PageSpeed Insights](https://pagespeed.web.dev/). The current repository includes large original JPEGs; create appropriately sized WebP/AVIF variants and use responsive image sources, especially for Golghar and gallery photos.
7. Publish useful, accurate local travel information with source links (e.g. verified opening hours and fees, transport, suggested itineraries). Earn relevant editorial links from legitimate travel resources rather than purchasing backlinks.

Google may take days or weeks to recrawl changes; neither sitemap submission nor metadata guarantees indexing or rankings. See [Google's sitemap guidance](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap) and [recrawl guidance](https://developers.google.com/search/docs/crawling-indexing/ask-google-to-recrawl).
