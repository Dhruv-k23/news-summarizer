import json
import os
import urllib.request
import urllib.parse
import re

# Constants for API endpoints
HUGGINGFACE_MODELS = [
    "https://api-inference.huggingface.co/models/facebook/bart-large-cnn",
    "https://api-inference.huggingface.co/models/sshleifer/distilbart-cnn-12-6"
]
TAVILY_ENDPOINT = "https://api.tavily.com/search"

# Retrieve secrets from environment variables
HF_TOKEN = os.environ.get("HF_API_TOKEN")
TAVILY_TOKEN = os.environ.get("TAVILY_API_TOKEN")

def fetch_article_content(url):
    """
    Uses Tavily API to retrieve news article contents from a given URL.
    Performs cleaning and basic post-processing on retrieved text.
    """
    if not TAVILY_TOKEN:
        raise ValueError("Missing Tavily API token in environment.")
    domain = urllib.parse.urlparse(url).netloc
    query_payload = json.dumps({
        "api_key": TAVILY_TOKEN,
        "query": f"content from {url}",
        "search_depth": "basic",
        "include_answer": True,
        "include_raw_content": True,
        "max_results": 1,
        "include_domains": [domain],
    }).encode("utf-8")
    try:
        req = urllib.request.Request(
            TAVILY_ENDPOINT, data=query_payload, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        candidates = []
        if data.get("results"):
            res = data["results"][0]
            candidates = [res.get("raw_content"), res.get("content")]
        candidates.append(data.get("answer"))
        for text in candidates:
            if text and len(text) > 200:
                return strip_boilerplate(text)
        raise RuntimeError("Insufficient content from Tavily for provided URL.")
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise RuntimeError("Tavily API token invalid.")
        elif e.code == 429:
            raise RuntimeError("Tavily API rate limited; try again later.")
        raise RuntimeError(f"Tavily API error [{e.code}]: {e.read().decode('utf-8')}")
    except Exception as exc:
        raise RuntimeError(f"Tavily API exception: {str(exc)}")

def strip_boilerplate(txt):
    """
    Remove navigation/textual noise, URLs, and emails from extracted content for analysis/summarization.
    """
    txt = re.sub(r'\s+', ' ', txt)
    txt = re.sub(r'https?://\S+', '', txt)
    txt = re.sub(r'\S+@\S+', '', txt)
    for pat in [
        r'Subscribe.*?(?=\.)', r'Follow us.*?(?=\.)', r'Share this.*?(?=\.)',
        r'Advertisement.*?(?=\.)', r'Cookie policy.*?(?=\.)',
        r'Privacy policy.*?(?=\.)', r'Terms of service.*?(?=\.)',
        r'Sign up.*?(?=\.)', r'Log in.*?(?=\.)', r'Read more.*?(?=\.)'
    ]:
        txt = re.sub(pat, '', txt, flags=re.IGNORECASE)
    txt = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)\'\"]', ' ', txt)
    return re.sub(r'\s+', ' ', txt).strip()

def summarize_news(text):
    """
    Summarizes news content using the Hugging Face Inference API.
    Implements fallback model and, if all else fails, extractive summarization.
    """
    if not HF_TOKEN:
        raise RuntimeError("No Hugging Face API token set.")
    clean_text = preprocess_for_summarization(text)
    if len(clean_text) < 100:
        raise ValueError("Article too short for summarization.")
    if len(clean_text) > 4000:
        last_period = clean_text.rfind('.', 3500)
        clean_text = clean_text[:last_period + 1] if last_period > 3500 else clean_text[:4000]
    for model_url in HUGGINGFACE_MODELS:
        try:
            return call_hf_model(model_url, clean_text)
        except Exception:
            continue
    return fallback_extractive_summary(clean_text)

def preprocess_for_summarization(text):
    """
    Prepares text for inference APIs by removing noise/short sentences and fixing formatting.
    """
    text = re.sub(r'https?://\S+', '', text)
    text = re.sub(r'\S+@\S+', '', text)
    text = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)\'\"]', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return '. '.join(s.strip() for s in text.split('.') if len(s.strip()) > 20)

def fallback_extractive_summary(text):
    """
    Fallback method for summarization: returns first 8 substantial sentences.
    """
    sents = [s.strip() for s in text.split('.') if len(s.strip()) > 30][:8]
    summary = '. '.join(sents)
    return "[Extractive Summary] " + (summary[:600] + '...' if len(summary) > 600 else summary)

def call_hf_model(api_url, text):
    """
    Calls Hugging Face model endpoint for text summarization.
    """
    req = urllib.request.Request(
        api_url,
        data=json.dumps({
            "inputs": text,
            "parameters": {
                "min_length": 80,
                "max_length": 300,
                "do_sample": False,
                "early_stopping": True,
                "length_penalty": 1.0,
                "no_repeat_ngram_size": 3,
            },
            "options": {"wait_for_model": True}
        }).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {HF_TOKEN}",
            "Content-Type": "application/json"
        }
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        resp = json.loads(response.read().decode("utf-8"))
        if isinstance(resp, list) and "summary_text" in resp[0]:
            return resp[0]["summary_text"]
        if isinstance(resp, dict) and "summary_text" in resp:
            return resp["summary_text"]
        if isinstance(resp, list) and "generated_text" in resp[0]:
            return resp[0]["generated_text"]
        if isinstance(resp, dict) and "generated_text" in resp:
            return resp["generated_text"]
        raise RuntimeError("Unexpected Hugging Face API response.")

def classify_article(domain, url_path, text):
    """
    Determines the category of the news article using heuristics from path and content.
    """
    categories = {
        'technology': ['tech', 'technology', 'gadgets', 'ai', 'software', 'hardware', 'internet', 'digital'],
        'sports': ['sports', 'football', 'basketball', 'baseball', 'soccer', 'tennis', 'golf', 'olympics', 'nfl', 'nba'],
        'business': ['business', 'finance', 'economy', 'market', 'stock', 'investment', 'money', 'trade', 'commerce'],
        'politics': ['politics', 'government', 'election', 'congress', 'senate', 'president', 'policy', 'law'],
        'health': ['health', 'medicine', 'medical', 'doctor', 'hospital', 'wellness'],
        'science': ['science', 'research', 'climate', 'environment', 'space', 'nasa', 'biology'],
        'entertainment': ['entertainment', 'movie', 'film', 'music', 'tv', 'hollywood'],
        'world': ['world', 'international', 'global', 'foreign', 'war', 'conflict', 'diplomacy'],
        'lifestyle': ['lifestyle', 'fashion', 'food', 'travel', 'culture', 'home', 'style'],
    }
    for cat, keys in categories.items():
        if any(key in url_path for key in keys):
            return cat.title()
    dom_map = {
        'espn.com': 'Sports', 'bloomberg.com': 'Business', 'techcrunch.com': 'Technology',
        'theverge.com': 'Technology', 'arstechnica.com': 'Technology', 'wired.com': 'Technology',
        'engadget.com': 'Technology', 'forbes.com': 'Business', 'wsj.com': 'Business'
    }
    if domain in dom_map:
        return dom_map[domain]
    content_l = text.lower()
    content_scores = {}
    keywords = {
        "technology": ['technology', 'software', 'ai'],
        "business": ['market', 'business', 'finance', 'stock'],
        "sports": ['game', 'team', 'player', 'coach', 'score'],
        "politics": ['president', 'government', 'election', 'policy'],
        "health": ['health', 'medical', 'disease'],
        "science": ['science', 'research', 'experiment'],
        "entertainment": ['movie', 'music', 'celebrity'],
    }
    for cat, words in keywords.items():
        matches = sum(word in content_l for word in words)
        if matches > 1:
            return cat.title()
    return "General"

def lambda_handler(event, context):
    """
    AWS Lambda entry point: orchestrates extraction, summarization, and category classification.
    """
    try:
        data = json.loads(event.get("body", "{}"))
        url = data.get("url")
        if not url:
            return _response(400, {"error": "Missing URL in request body"})
        try:
            article = fetch_article_content(url)
        except Exception as err:
            return _response(400, {"error": f"Error extracting article: {str(err)}"})
        try:
            summary = summarize_news(article)
        except Exception as err:
            return _response(500, {"error": f"Summarization failed: {str(err)}"})
        parsed = urllib.parse.urlparse(url)
        domain = parsed.netloc.lstrip("www.")
        path = parsed.path.lower()
        name_map = {
            'bbc.com': 'BBC News', 'cnn.com': 'CNN', 'reuters.com': 'Reuters',
            'nytimes.com': 'The New York Times', 'washingtonpost.com': 'The Washington Post',
            'theguardian.com': 'The Guardian', 'techcrunch.com': 'TechCrunch',
            'theverge.com': 'The Verge', 'arstechnica.com': 'Ars Technica', 'wired.com': 'WIRED',
            'engadget.com': 'Engadget', 'forbes.com': 'Forbes', 'bloomberg.com': 'Bloomberg',
            'wsj.com': 'The Wall Street Journal', 'apnews.com': 'AP', 'npr.org': 'NPR',
            'wikipedia.org': 'Wikipedia', 'espn.com': 'ESPN', 'foxnews.com': 'Fox News',
            'cbsnews.com': 'CBS News', 'nbcnews.com': 'NBC News'
        }
        news_source = name_map.get(domain, domain.title())
        category = classify_article(domain, path, article)
        return _response(200, {
            "summary": summary,
            "url": url,
            "domain": domain,
            "source": news_source,
            "category": category,
            "text_length": len(article),
            "extraction_method": "Tavily API",
            "success": True,
        })
    except json.JSONDecodeError:
        return _response(400, {"error": "Malformed JSON input."})
    except Exception as e:
        return _response(500, {"error": f"Internal server error: {str(e)}"})

def _response(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body),
    }
