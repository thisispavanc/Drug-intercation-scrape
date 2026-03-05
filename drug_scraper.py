import requests
import csv
import math
import re
import logging
from pathlib import Path
from typing import List, Dict, Tuple
from dataclasses import dataclass
from config import DEFAULT_HEADERS, DEFAULT_OUTPUT_DIR, DRUGBANK_BASE_URL


@dataclass
class DrugInteraction:
    drugbank_id: str
    interacting_drug: str
    interaction_description: str


class DrugBankScraper:
    
    def __init__(self, headers=None, output_dir=DEFAULT_OUTPUT_DIR):
        self.headers = headers or DEFAULT_HEADERS
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
        logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
        self.logger = logging.getLogger(__name__)
    
    def fetch_page(self, drug_id: str, start: int, page_size: int = 100) -> Dict:
        url = f"{DRUGBANK_BASE_URL}/drugs/{drug_id}/drug_interactions.json"
        params = {
            "group": "approved", "draw": 1, "start": start, "length": page_size,
            "search[value]": "", "search[regex]": "false",
            "columns[0][data]": 0, "columns[0][searchable]": "true", "columns[0][orderable]": "true",
            "columns[1][data]": 1, "columns[1][searchable]": "true", "columns[1][orderable]": "true",
        }
        
        self.session.headers.update({"Referer": f"{DRUGBANK_BASE_URL}/drugs/{drug_id}"})
        response = self.session.get(url, params=params)
        response.raise_for_status()
        return response.json()
    
    def parse_row(self, raw_row: List[str]):
        if len(raw_row) < 2:
            return None
            
        drug_html, interaction_text = raw_row[0], raw_row[1]
        
        db_id_match = re.search(r'/drugs/(DB\d+)', drug_html)
        drugbank_id = db_id_match.group(1) if db_id_match else ""
        
        drug_name_match = re.search(r'>([^<]+)</a>', drug_html)
        drug_name = drug_name_match.group(1) if drug_name_match else ""
        
        if not drugbank_id or not drug_name:
            return None
            
        return DrugInteraction(drugbank_id, drug_name, interaction_text)
    
    def scrape_drug(self, drug_name: str, drug_id: str) -> List[DrugInteraction]:
        self.logger.info(f"Scraping {drug_name} ({drug_id})")
        
        first_page = self.fetch_page(drug_id, 0)
        total_records = first_page.get("recordsTotal", 0)
        
        if total_records == 0:
            return []
        
        interactions = []
        page_size = 100
        total_pages = math.ceil(total_records / page_size)
        
        for page in range(total_pages):
            start = page * page_size
            page_data = first_page if page == 0 else self.fetch_page(drug_id, start, page_size)
            
            for raw_row in page_data.get("data", []):
                interaction = self.parse_row(raw_row)
                if interaction:
                    interactions.append(interaction)
        
        return interactions
    
    def save_csv(self, drug_name: str, interactions: List[DrugInteraction]) -> str:
        filename = f"{drug_name.lower().replace(' ', '_')}_interactions.csv"
        filepath = self.output_dir / filename
        
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['DrugBank_ID', 'interacting_drug', 'interaction'])
            
            for interaction in interactions:
                writer.writerow([interaction.drugbank_id, interaction.interacting_drug, interaction.interaction_description])
        
        self.logger.info(f"Saved {len(interactions)} interactions to {filepath}")
        return str(filepath)
    
    def scrape_single(self, drug_name: str, drug_id: str) -> Dict:
        try:
            interactions = self.scrape_drug(drug_name, drug_id)
            filepath = self.save_csv(drug_name, interactions)
            return {
                "drug": drug_name,
                "status": "success",
                "interactions_count": len(interactions),
                "file_path": filepath
            }
        except Exception as e:
            self.logger.error(f"Failed {drug_name}: {str(e)}")
            return {"drug": drug_name, "status": "error", "error": str(e)}
    
    def scrape_batch(self, drug_list: List[Tuple[str, str]]) -> List[Dict]:
        results = []
        for drug_name, drug_id in drug_list:
            result = self.scrape_single(drug_name, drug_id)
            results.append(result)
        
        successful = sum(1 for r in results if r["status"] == "success")
        total_interactions = sum(r.get("interactions_count", 0) for r in results if r["status"] == "success")
        
        self.logger.info(f"Batch complete: {successful}/{len(drug_list)} successful, {total_interactions} total interactions")
        return results


if __name__ == "__main__":
    scraper = DrugBankScraper()
    result = scraper.scrape_single("Brivaracetam", "DB08963")
    print(result)