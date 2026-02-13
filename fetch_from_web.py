import requests
from urllib.parse import quote

def fetch_from_web(query):
    print("Searching Wikipedia for:", query)

    # Wikipedia search API
    search_url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "list": "search",
        "srsearch": query,
        "format": "json"
    }
    
    headers = {
        "User-Agent": "AI-Data-Miner/1.0 (example@example.com)"
    }

    # search request
    response = requests.get(search_url, params=params, headers=headers)
    print("Search status:", response.status_code)

    if response.status_code != 200:
        return None, None

    data = response.json()
    print("Search results count:", len(data.get("query", {}).get("search", [])))

    if not data.get("query") or not data["query"]["search"]:
        return None, None

    # get the top result title
    page_title = data["query"]["search"][0]["title"]
    print("Top page title:", page_title)

    # encode the title
    encoded_title = quote(page_title)
    page_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded_title}"

    # summary request
    page_response = requests.get(page_url, headers=headers)
    print("Summary status:", page_response.status_code)

    if page_response.status_code != 200:
        return None, None

    page_data = page_response.json()
    return page_title, page_data.get("extract", "")
