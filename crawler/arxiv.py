import httpx
import feedparser
from datetime import datetime
from typing import List, Dict, Optional
import xml.etree.ElementTree as ET

class ArxivCrawler:
    def __init__(self):
        self.base_url = "http://export.arxiv.org/api/query"
    
    async def search_papers(self, query: str, max_results: int = 5) -> List[Dict]:
        """Search academic papers on arXiv"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    self.base_url,
                    params={
                        "search_query": f"all:{query}",
                        "start": 0,
                        "max_results": max_results,
                        "sortBy": "submittedDate",
                        "sortOrder": "descending"
                    }
                )
                
                # Parse XML response
                root = ET.fromstring(response.text)
                ns = {'atom': 'http://www.w3.org/2005/Atom'}
                
                papers = []
                for entry in root.findall('atom:entry', ns):
                    paper = {
                        'title': entry.find('atom:title', ns).text.strip(),
                        'summary': entry.find('atom:summary', ns).text.strip(),
                        'content': entry.find('atom:summary', ns).text.strip(),
                        'source': 'arXiv',
                        'source_url': entry.find('atom:id', ns).text,
                        'author': ', '.join([
                            author.find('atom:name', ns).text 
                            for author in entry.findall('atom:author', ns)
                        ]),
                        'published_date': datetime.strptime(
                            entry.find('atom:published', ns).text,
                            '%Y-%m-%dT%H:%M:%SZ'
                        ),
                        'tags': [
                            cat.get('term') 
                            for cat in entry.findall('atom:category', ns)
                        ]
                    }
                    papers.append(paper)
                
                return papers
        except Exception as e:
            print(f"arXiv error: {e}")
            return []