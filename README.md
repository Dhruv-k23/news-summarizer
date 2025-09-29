# Serverless News Summarizer

This project is a serverless news article summarizer built using AWS Lambda and API Gateway. It takes a news article URL as input and returns a concise summary of the article, along with metadata like source, category, and extraction method.

---

## Overview

The system works by receiving a POST request with a news article URL, extracting the full article text using the Tavily API, summarizing it using the Hugging Face NLP models, and classifying the article into categories like Sports, Politics, Technology, etc. The function runs on AWS Lambda and is triggered via an API Gateway REST endpoint.

---

## Components & Architecture

### AWS Lambda Function
- Runs the Python code that processes the article summarization workflow.
- Retrieves article content, cleans and preprocesses it.
- Calls NLP models from Hugging Face to generate summaries.
- Categorizes the article based on keywords and domain.
- Returns a JSON response with summary and metadata.

### API Gateway
- Provides a REST API endpoint to trigger the Lambda function.
- Accepts POST requests with JSON containing the `url` of the news article.
- Manages stages/environments (like prod, dev) for smooth deployment.
- Configured with CORS to allow requests from any origin/web apps.

### CORS (Cross-Origin Resource Sharing)
- Configured on API Gateway to allow cross-origin HTTP requests.
- Enables frontend websites or other clients hosted on different domains to call the API without restrictions.

---

## API Keys

Two API keys (stored as environment variables) are required in the Lambda environment:

- **HF_API_TOKEN**: Hugging Face API token for accessing text summarization models.
- **TAVILY_API_TOKEN**: Tavily API token to extract clean text content from news article URLs.

---

## How to Run (PowerShell)

You can interact with this live deployed API via PowerShell using the `Invoke-RestMethod` command. This command sends a POST request with a JSON body containing the news URL to be summarized.

Invoke-RestMethod -Uri "https://r63p150tg4.execute-api.ap-southeast-2.amazonaws.com/prod/progress" -Method POST -ContentType "application/json" -Body '{"url": "https://www.newindianexpress.com/sport/cricket/2025/Sep/29/bcci-pushes-for-pakistan-minister-naqvis-ouster-from-acc-after-he-walks-away-with-asia-cup-trophy"}'


### Example Response

{
"summary": "National mediation conference concludes in Bhubaneswar. Justice MM Sundaresh of the Supreme Court said mediation is an age-old tradition in the country and there is a need to bring it to the forefront now. Union ministers, judges of Supreme Court and Orissa High Court emphasised strengthening of the alternative dispute redressal mechanisms to reduce litigations and ease the burden on courts. Odisha has been always a land of mediators, Union Education minister Dharmendra Pradhan said.",
"url": "https://www.newindianexpress.com/sport/cricket/2025/Sep/29/bcci-pushes-for-pakistan-minister-naqvis-ouster-from-acc-after-he-walks-away-with-asia-cup-trophy",
"domain": "newindianexpress.com",
"source": "Newindianexpress.Com",
"category": "General",
"text_length": 1865,
"extraction_method": "Tavily API",
"success": true
}

---

## Notes & Benefits

- Fully serverless architecture with no server maintenance.
- Scales automatically on demand.
- Uses advanced NLP to provide high-quality article summaries.
- Secured API keys stored as Lambda environment variables.
- CORS enabled for use in frontend applications.
- API Gateway stages allow better version management.
- Robust error handling for invalid or short inputs.

---

## Summary

This project showcases integrating multiple APIs (Tavily for article extraction, Hugging Face for summarization) inside a Lambda function exposed via API Gateway. It demonstrates the power of serverless architecture for scalable, on-demand tasks like automated news summarization.

---
## SCREENSHOTS

![Architecture Diagram](images/1.png)
![Architecture Diagram](images/2.png)
![flow](images/3.png)
![lambda](images/4.png)
![Api gateway](images/5.png)