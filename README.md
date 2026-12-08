# Social Media Analytics Project: Critic and User Reviews on *Spider-Man (2002)*

**Name:** Ayandeep Maji  
**Roll No:** MBA24057  
**Primary Notebook:** [`SMA_Final_Project.ipynb`](SMA_Final_Project.ipynb) (executed in-place with all outputs, bolded excerpts, and charts rendered)  
**Standalone Scraper:** [`scraper.py`](scraper.py) (`requests` + `BeautifulSoup`)  
**Datasets:** [`cinafilm_spiderman_2002_reviews.csv`](cinafilm_spiderman_2002_reviews.csv) & [`Topic-Distributions.csv`](Topic-Distributions.csv)

---

## 1. Project Scope
This project scrapes and analyzes **only** reviews for **Spider-Man (2002)** from Cinafilm (`https://www.cinafilm.com/movies/spider-man-2002/reviews/`), comparing **Critic reviews** (`/critic-reviews/`) and **User reviews** (`/user-reviews/`) across cleaning, preprocessing, TF-IDF feature extraction, spaCy POS/NER, lexicon & ML sentiment analysis, and MALLET / Tomotopy topic modelling.

---

## 2. Dataset Breakdown (`cinafilm_spiderman_2002_reviews.csv`)

| Reviewer Segment | Scraped Reviews | Mean Rating (`0–10`) | Median Rating | Retained After Cleaning | Mean Processed Words (`Sec. 8`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Critics** | 147 | 7.84 | 8.0 | 141 | 10.4 |
| **Users (Audience)** | 968 | 8.24 | 8.0 | 658 (`645` in Sec. 8) | 34.7 |
| **Total** | **1,115** | **8.19** | **8.0** | **799 (`786` in Sec. 8)** | — |

*Rating gap test (Critic vs. User): Mann-Whitney `U = 58,259.5` (`p = 1.56e-4`), Welch's `t = -3.220` (`p = 1.48e-3`).*

---

## 3. Methodology & Key Findings

| Analytical Stage | Tools / Methods | Key Empirical Finding |
| :--- | :--- | :--- |
| **Scraping** | `requests` + `BeautifulSoup` (`html.parser`) + `re` | Collected all 8 Critic pages (`147`) and 49 User pages (`968`) for *Spider-Man (2002)* with full `[itemprop="reviewBody"]` text. |
| **Preprocessing & TF-IDF** | NLTK (`PorterStemmer`, `WordNetLemmatizer`), `TfidfVectorizer(1, 2)` | Critics highlight `sam raimi`, `comic book`, `adaptation`, and `fun`; Users emphasize `green goblin`, `action`, `tobey maguire`, and `willem dafoe`. |
| **POS & NER** | `spaCy` (`en_core_web_sm`) | Noun–Adjective pairs contrast Critic craft (`comic adaptation`, `right balance`) with User nostalgia (`high school`, `great power`, `great responsibility`). |
| **Sentiment (Lexicon vs. ML)** | VADER, TextBlob, `TF-IDF + LogisticRegression` | Users score higher mean VADER (`0.662` vs. `0.493`). VADER/TextBlob align ~`80%` on Users vs. `70.2%`/`64.5%` on Critics; LogisticRegression hits `82.8%` (Critics) and `71.2%` (Users). |
| **Topic Modelling** | `little_mallet_wrapper` (`mallet-2.0.8`) & `tomotopy.LDAModel` | Critic `c_v = 0.7702` separates direction, performance, and popcorn spectacle; User `c_v = 0.4316` separates nostalgia, Peter's origin, Green Goblin, and cheesy dialogue/CGI. |

---

## 4. Local Reproduction Steps

```bash
# 1. Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 2. Install dependencies and models
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# 3. Run the standalone Cinafilm Spider-Man (2002) scraper
python scraper.py

# 4. Execute the notebook in-place and export Topic-Distributions.csv
jupyter nbconvert --to notebook --execute --inplace SMA_Final_Project.ipynb
```
