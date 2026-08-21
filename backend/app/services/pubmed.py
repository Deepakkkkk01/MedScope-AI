import os
import re
import logging
from typing import List, Dict, Optional, Any
import httpx
import xmltodict
from diskcache import Cache
from ..api.schemas import PubMedArticle
from ..config import settings

logger = logging.getLogger(__name__)

# Initialize disk cache for PubMed responses
cache_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), settings.CACHE_DIR)
cache = Cache(cache_path)

class PubMedAPIError(Exception):
    """Base exception for PubMed API errors."""
    pass

class PubMedRateLimitError(PubMedAPIError):
    """Raised when NCBI PubMed rate limits (HTTP 429)."""
    pass

class PubMedTimeoutError(PubMedAPIError):
    """Raised when NCBI PubMed request times out."""
    pass

class PubMedConnectionError(PubMedAPIError):
    """Raised when connection to NCBI PubMed fails."""
    pass

class PubMedClient:
    """
    Asynchronous NCBI E-Utilities Client for PubMed search and XML article retrieval.
    Includes caching, rate limiting compliance, and structured XML extraction.
    """

    BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

    def __init__(self):
        self.headers = {
            "User-Agent": f"MedScope2.0/{settings.VERSION} ({settings.NCBI_EMAIL})"
        }
        self.api_key = settings.NCBI_API_KEY

    def _get_base_params(self) -> Dict[str, str]:
        params = {
            "email": settings.NCBI_EMAIL,
            "tool": "MedScope_AI"
        }
        if self.api_key:
            params["api_key"] = self.api_key
        return params

    async def search_pmids(self, query: str, max_results: int = 35) -> List[str]:
        """
        Calls esearch.fcgi to retrieve candidate PMIDs for a given search query.
        """
        cache_key = f"esearch:{query}:{max_results}"
        if cache_key in cache:
            logger.info(f"Returning cached PMIDs for query: {query[:50]}")
            return cache[cache_key]

        params = self._get_base_params()
        params.update({
            "db": "pubmed",
            "term": query,
            "retmode": "json",
            "retmax": str(max_results),
            "sort": "relevance"
        })

        async with httpx.AsyncClient(timeout=15.0, headers=self.headers) as client:
            try:
                response = await client.get(f"{self.BASE_URL}/esearch.fcgi", params=params)
                
                if response.status_code == 429:
                    raise PubMedRateLimitError("NCBI PubMed E-Utilities rate limit reached. Please wait a moment or configure an NCBI_API_KEY in settings.")
                if response.status_code >= 500:
                    raise PubMedAPIError(f"NCBI PubMed server error ({response.status_code}). Please try again later.")
                
                response.raise_for_status()
                data = response.json()
                pmids = data.get("esearchresult", {}).get("idlist", [])

                # If boolean query returned zero results, try fallback with simple unquoted tokens
                if not pmids:
                    simple_query = re.sub(r'\[.*?\]', '', query).replace('AND', '').replace('OR', '').replace('(', '').replace(')', '').replace('"', '')
                    simple_tokens = " ".join(simple_query.split()[:5])
                    if simple_tokens and simple_tokens != query:
                        logger.info(f"Retrying PubMed search with relaxed tokens: {simple_tokens}")
                        params["term"] = simple_tokens
                        res_fallback = await client.get(f"{self.BASE_URL}/esearch.fcgi", params=params)
                        if res_fallback.status_code == 200:
                            pmids = res_fallback.json().get("esearchresult", {}).get("idlist", [])

                cache.set(cache_key, pmids, expire=86400 * 3)  # cache 3 days
                return pmids
            except (PubMedRateLimitError, PubMedAPIError):
                raise
            except httpx.TimeoutException as te:
                logger.error(f"Timeout connecting to PubMed esearch: {te}")
                raise PubMedTimeoutError("Connection to NCBI PubMed timed out while searching literature.") from te
            except httpx.NetworkError as ne:
                logger.error(f"Network error connecting to PubMed: {ne}")
                raise PubMedConnectionError(f"Unable to connect to NCBI PubMed API: {str(ne)}") from ne
            except Exception as e:
                logger.error(f"Error during PubMed esearch: {e}")
                raise PubMedAPIError(f"PubMed search failed: {str(e)}") from e

    async def fetch_articles_by_pmids(self, pmids: List[str]) -> List[PubMedArticle]:
        """
        Calls efetch.fcgi to retrieve full PubMed XML records for a list of PMIDs.
        """
        if not pmids:
            return []

        # Check cached articles first
        articles: List[PubMedArticle] = []
        missing_pmids: List[str] = []

        for pmid in pmids:
            article_cache_key = f"article:{pmid}"
            if article_cache_key in cache:
                cached_data = cache[article_cache_key]
                articles.append(PubMedArticle(**cached_data))
            else:
                missing_pmids.append(pmid)

        if not missing_pmids:
            return articles

        params = self._get_base_params()
        params.update({
            "db": "pubmed",
            "id": ",".join(missing_pmids),
            "retmode": "xml"
        })

        async with httpx.AsyncClient(timeout=25.0, headers=self.headers) as client:
            try:
                response = await client.get(f"{self.BASE_URL}/efetch.fcgi", params=params)
                
                if response.status_code == 429:
                    raise PubMedRateLimitError("NCBI PubMed E-Utilities rate limit reached during article fetch.")
                if response.status_code >= 500:
                    raise PubMedAPIError(f"NCBI PubMed server error ({response.status_code}) during article fetch.")
                
                response.raise_for_status()
                parsed_articles = self._parse_pubmed_xml(response.text)

                for art in parsed_articles:
                    cache.set(f"article:{art.pmid}", art.model_dump(), expire=86400 * 7)
                    articles.append(art)

            except (PubMedRateLimitError, PubMedAPIError):
                raise
            except httpx.TimeoutException as te:
                logger.error(f"Timeout during PubMed efetch: {te}")
                raise PubMedTimeoutError("Connection to NCBI PubMed timed out while fetching article records.") from te
            except httpx.NetworkError as ne:
                logger.error(f"Network error during PubMed efetch: {ne}")
                raise PubMedConnectionError(f"Network error during PubMed XML fetch: {str(ne)}") from ne
            except Exception as e:
                logger.error(f"Error during PubMed efetch: {e}")
                raise PubMedAPIError(f"Failed to fetch PubMed XML records: {str(e)}") from e

        # Preserve order of original input PMIDs
        pmid_to_art = {a.pmid: a for a in articles}
        sorted_articles = [pmid_to_art[p] for p in pmids if p in pmid_to_art]
        return sorted_articles

    def _parse_pubmed_xml(self, xml_content: str) -> List[PubMedArticle]:
        """
        Parses NCBI PubmedArticleSet XML into structured PubMedArticle models.
        """
        articles: List[PubMedArticle] = []
        try:
            data = xmltodict.parse(xml_content)
        except Exception as e:
            logger.error(f"Failed to parse XML with xmltodict: {e}")
            return []

        article_set = data.get("PubmedArticleSet", {})
        if not article_set:
            return []

        raw_articles = article_set.get("PubmedArticle", [])
        if isinstance(raw_articles, dict):
            raw_articles = [raw_articles]

        for item in raw_articles:
            try:
                medline = item.get("MedlineCitation", {})
                pmid = str(medline.get("PMID", {}).get("#text") or medline.get("PMID") or "")
                if not pmid:
                    continue

                article_data = medline.get("Article", {})
                title = article_data.get("ArticleTitle", "No Title")
                if isinstance(title, dict):
                    title = title.get("#text", "No Title")
                title = re.sub(r'<.*?>', '', str(title))

                # Parse Abstract
                abstract_data = article_data.get("Abstract", {}).get("AbstractText", "")
                abstract_parts: Dict[str, str] = {}
                full_abstract = ""

                if isinstance(abstract_data, list):
                    texts = []
                    for part in abstract_data:
                        if isinstance(part, dict):
                            label = part.get("@Label", "SECTION").upper()
                            text = part.get("#text", "")
                            if text:
                                clean_t = re.sub(r'<.*?>', '', str(text))
                                abstract_parts[label] = clean_t
                                texts.append(f"{label}: {clean_t}")
                        elif isinstance(part, str):
                            texts.append(part)
                    full_abstract = " ".join(texts)
                elif isinstance(abstract_data, dict):
                    label = abstract_data.get("@Label", "ABSTRACT").upper()
                    text = abstract_data.get("#text", "")
                    clean_t = re.sub(r'<.*?>', '', str(text))
                    abstract_parts[label] = clean_t
                    full_abstract = clean_t
                elif isinstance(abstract_data, str):
                    full_abstract = re.sub(r'<.*?>', '', abstract_data)

                # Skip articles without meaningful abstract
                if not full_abstract or len(full_abstract.strip()) < 40:
                    continue

                # Parse Authors
                author_list = article_data.get("AuthorList", {}).get("Author", [])
                if isinstance(author_list, dict):
                    author_list = [author_list]
                authors = []
                for auth in author_list:
                    if isinstance(auth, dict):
                        last = auth.get("LastName", "")
                        initials = auth.get("Initials", "")
                        if last:
                            authors.append(f"{last} {initials}".strip())

                # Journal & Date
                journal_info = article_data.get("Journal", {})
                journal_name = journal_info.get("Title") or journal_info.get("ISOAbbreviation") or "Biomedical Journal"

                pub_date_info = journal_info.get("JournalIssue", {}).get("PubDate", {})
                pub_year = None
                if "Year" in pub_date_info:
                    try:
                        pub_year = int(pub_date_info["Year"])
                    except (ValueError, TypeError):
                        pass
                pub_date_str = str(pub_date_info.get("Year", ""))

                # DOI
                doi = None
                article_ids = item.get("PubmedData", {}).get("ArticleIdList", {}).get("ArticleId", [])
                if isinstance(article_ids, dict):
                    article_ids = [article_ids]
                for aid in article_ids:
                    if isinstance(aid, dict) and aid.get("@IdType") == "doi":
                        doi = aid.get("#text")
                        break

                # MeSH Terms
                mesh_list = medline.get("MeshHeadingList", {}).get("MeshHeading", [])
                if isinstance(mesh_list, dict):
                    mesh_list = [mesh_list]
                mesh_terms = []
                for mh in mesh_list:
                    if isinstance(mh, dict):
                        desc = mh.get("DescriptorName", {})
                        term_name = desc.get("#text") if isinstance(desc, dict) else desc
                        if term_name:
                            mesh_terms.append(str(term_name))

                # Publication Types
                pub_type_list = article_data.get("PublicationTypeList", {}).get("PublicationType", [])
                if isinstance(pub_type_list, dict):
                    pub_type_list = [pub_type_list]
                pub_types = []
                for pt in pub_type_list:
                    if isinstance(pt, dict):
                        pt_name = pt.get("#text")
                    else:
                        pt_name = pt
                    if pt_name:
                        pub_types.append(str(pt_name))

                articles.append(PubMedArticle(
                    pmid=pmid,
                    title=title,
                    abstract=full_abstract,
                    abstract_structured=abstract_parts,
                    authors=authors[:10],
                    journal=journal_name,
                    pub_date=pub_date_str,
                    pub_year=pub_year,
                    doi=doi,
                    mesh_terms=mesh_terms[:8],
                    pub_types=pub_types,
                    url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
                ))
            except Exception as ex:
                logger.warning(f"Error parsing individual PubMed XML article: {ex}")
                continue

        return articles
