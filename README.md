# Drug Interaction Scraper

Simple tool to scrape drug interactions from DrugBank.

## Files

- `drug_scraper.py` - Main scraper
- `config.py` - Headers and settings  
- `requirements.txt` - Dependencies
- `batch_scraper.py` - Legacy batch scraper
- `bri.py` - Legacy single drug scraper
- `cleanup_csv.py` - Legacy CSV cleaner

## Usage

```python
from drug_scraper import DrugBankScraper

# Single drug
scraper = DrugBankScraper()
result = scraper.scrape_single("Aspirin", "DB00945")

# Multiple drugs  
drugs = [("Aspirin", "DB00945"), ("Ibuprofen", "DB00407")]
results = scraper.scrape_batch(drugs)
```

## Installation

```bash
pip install -r requirements.txt
python drug_scraper.py
```

## Output

CSV files saved to `interactions/` folder with format:
- DrugBank_ID
- interacting_drug  
- interaction