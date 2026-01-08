import requests

API_KEY = "Y0DYOAU1V8ALYPT8Y2YVS8QUYA36A7XTZJV2YGTWPST1D03DEWS4BVEANW5W4VK494JIRWYT5S1CVZUG"

def youtube_search(query):
    r = requests.get(
        "https://app.scrapingbee.com/api/v1/youtube/search",
        params={
            "api_key": API_KEY,
            "search": query,
            "language": "en"
        },
        timeout=15
    )

    r.raise_for_status()
    data = r.json()

    if not data.get("videos"):
        return None

    return data["videos"][0]  # eng birinchi natija
