from tavily import TavilyClient
from flask import current_app


def search(query, max_results=10, search_depth="advanced"):
    client = TavilyClient(api_key=current_app.config['TAVILY_API_KEY'])
    results = client.search(query=query, search_depth=search_depth, max_results=max_results)
    return [
        {
            "title":   r.get("title", ""),
            "url":     r.get("url", ""),
            "content": r.get("content", ""),
            "score":   r.get("score", 0.0)
        }
        for r in results.get("results", [])
    ]