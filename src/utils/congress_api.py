"""
Congress.gov API Client
"""
import requests
import time
from typing import Dict, List, Optional, Any
from src.config import CONGRESS_API_KEY, CONGRESS_API_BASE_URL, REQUEST_TIMEOUT, MAX_RETRIES
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class CongressAPIClient:
    """Client for interacting with Congress.gov API"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or CONGRESS_API_KEY
        self.base_url = CONGRESS_API_BASE_URL
        self.timeout = REQUEST_TIMEOUT
        self.max_retries = MAX_RETRIES
        self.session = requests.Session()
        
        if not self.api_key:
            logger.warning("No API key provided. Some requests may fail.")
    
    def _make_request(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        """
        Make a request to the Congress.gov API with retry logic
        
        Args:
            endpoint: API endpoint path
            params: Query parameters
            
        Returns:
            JSON response data or None if failed
        """
        url = f"{self.base_url}/{endpoint}"
        params = params or {}
        params["api_key"] = self.api_key
        
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Request to {endpoint} (attempt {attempt + 1}/{self.max_retries})")
                response = self.session.get(url, params=params, timeout=self.timeout)
                response.raise_for_status()
                return response.json()
            except requests.exceptions.RequestException as e:
                logger.error(f"Request failed: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    logger.error(f"Max retries reached for {endpoint}")
                    return None
        
        return None
    
    def get_bill(self, congress: str, bill_type: str, bill_number: str) -> Optional[Dict]:
        """Fetch bill details"""
        endpoint = f"bill/{congress}/{bill_type}/{bill_number}"
        return self._make_request(endpoint)
    
    def get_bill_actions(self, congress: str, bill_type: str, bill_number: str) -> Optional[Dict]:
        """Fetch bill actions"""
        endpoint = f"bill/{congress}/{bill_type}/{bill_number}/actions"
        return self._make_request(endpoint, {"limit": 250})
    
    def get_bill_committees(self, congress: str, bill_type: str, bill_number: str) -> Optional[Dict]:
        """Fetch committees associated with the bill"""
        endpoint = f"bill/{congress}/{bill_type}/{bill_number}/committees"
        return self._make_request(endpoint)
    
    def get_bill_cosponsors(self, congress: str, bill_type: str, bill_number: str) -> Optional[Dict]:
        """Fetch bill cosponsors"""
        endpoint = f"bill/{congress}/{bill_type}/{bill_number}/cosponsors"
        return self._make_request(endpoint, {"limit": 250})
    
    def get_bill_amendments(self, congress: str, bill_type: str, bill_number: str) -> Optional[Dict]:
        """Fetch bill amendments"""
        endpoint = f"bill/{congress}/{bill_type}/{bill_number}/amendments"
        return self._make_request(endpoint)
    
    def get_amendment_details(self, congress: str, amendment_type: str, amendment_number: str) -> Optional[Dict]:
        """Fetch amendment details"""
        endpoint = f"amendment/{congress}/{amendment_type}/{amendment_number}"
        return self._make_request(endpoint)
    
    def get_member(self, bioguide_id: str) -> Optional[Dict]:
        """Fetch member details by bioguide ID"""
        endpoint = f"member/{bioguide_id}"
        return self._make_request(endpoint)
    
    def get_committee(self, committee_code: str, chamber: str = None) -> Optional[Dict]:
        """Fetch committee details"""
        if chamber:
            endpoint = f"committee/{chamber}/{committee_code}"
        else:
            endpoint = f"committee/{committee_code}"
        return self._make_request(endpoint)
    
    def get_hearings_for_bill(self, congress: str, bill_type: str, bill_number: str) -> List[Dict]:
        """
        Fetch hearings related to a bill (note: direct association may not be in API)
        This will need to search through committee hearings
        """
        # Get the bill's committees first
        committees_data = self.get_bill_committees(congress, bill_type, bill_number)
        if not committees_data or "committees" not in committees_data:
            return []
        
        hearings = []
        for committee in committees_data.get("committees", []):
            committee_code = committee.get("systemCode", "")
            if committee_code:
                # Fetch hearings for this committee
                endpoint = f"hearing/{congress}"
                hearings_data = self._make_request(endpoint, {"limit": 100})
                if hearings_data and "hearings" in hearings_data:
                    hearings.extend(hearings_data["hearings"])
        
        return hearings
    
    def search_hearings(self, congress: str, bill_number: str = None) -> Optional[Dict]:
        """Search for hearings"""
        endpoint = f"hearing/{congress}"
        params = {"limit": 100}
        return self._make_request(endpoint, params)

