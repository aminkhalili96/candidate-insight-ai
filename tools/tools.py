# from langchain_community.utilities import SerpAPIWrapper
# class CustomSerpAPIWrapper(SerpAPIWrapper):
#     def __init__(self):
#         super(CustomSerpAPIWrapper, self).__init__()
#
#     @staticmethod
#     def _process_response(res: dict) -> str:
#         """Process response from SerpAPI."""
#         if "error" in res.keys():
#             raise ValueError(f"Got error from SerpAPI: {res['error']}")
#         if "answer_box" in res.keys() and "answer" in res["answer_box"].keys():
#             toret = res["answer_box"]["answer"]
#         elif "answer_box" in res.keys() and "snippet" in res["answer_box"].keys():
#             toret = res["answer_box"]["snippet"]
#         elif (
#             "answer_box" in res.keys()
#             and "snippet_highlighted_words" in res["answer_box"].keys()
#         ):
#             toret = res["answer_box"]["snippet_highlighted_words"][0]
#         elif (
#             "sports_results" in res.keys()
#             and "game_spotlight" in res["sports_results"].keys()
#         ):
#             toret = res["sports_results"]["game_spotlight"]
#         elif (
#             "knowledge_graph" in res.keys()
#             and "description" in res["knowledge_graph"].keys()
#         ):
#             toret = res["knowledge_graph"]["description"]
#         elif "snippet" in res["organic_results"][0].keys():
#             toret = res["organic_results"][0]["link"]
#
#         else:
#             toret = "No good search result found"
#         return toret
#
#
# def get_profile_url(name: str):
#     """Searches for Linkedin or twitter Profile Page."""
#     search = CustomSerpAPIWrapper()
#     res = search.run(f"{name}")
#     return res

try:
    from langchain_community.tools.tavily_search import TavilySearchResults
except ImportError:  # pragma: no cover - optional dependency
    TavilySearchResults = None

from config import require_env


def get_profile_url_tavily(name: str):
    """Searches for LinkedIn Profile Page."""
    if TavilySearchResults is None:
        raise RuntimeError(
            "langchain-community is not installed. "
            "Install it with 'pip install langchain-community' to enable Tavily search."
        )
    require_env("TAVILY_API_KEY")
    search = TavilySearchResults(max_results=5)
    res = search.run(f"{name} linkedin")
    
    # Tavily returns a list of results, extract the first LinkedIn URL
    if isinstance(res, list) and len(res) > 0:
        # Look for LinkedIn URLs in the results
        for item in res:
            if isinstance(item, dict):
                url = item.get("url", "")
                if "linkedin.com" in url.lower():
                    return url
                # Also check content for LinkedIn URLs
                content = item.get("content", "")
                if "linkedin.com" in content.lower():
                    import re
                    url_match = re.search(r'https?://[^\s]*linkedin\.com[^\s]*', content)
                    if url_match:
                        return url_match.group(0)
        # If no LinkedIn URL found, return first result URL
        if isinstance(res[0], dict):
            return res[0].get("url", str(res[0]))
    
    if isinstance(res, str):
        import re

        match = re.search(r"https?://[^\s]*linkedin\.com[^\s]*", res, re.IGNORECASE)
        if match:
            return match.group(0)
    
    return str(res)
