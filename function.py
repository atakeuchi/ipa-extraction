import requests
from bs4 import BeautifulSoup
import re
import spacy 
import pandas as pd


from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time

def get_ipa_selenium(word, language='it'):
    """
    Fetches the Collins Italian-English dictionary page using a headless Chrome browser 
    via Selenium to bypass JavaScript anti-scraping defenses and extracts the IPA.
    
    Args:
        word (str): The word to search.
        
    Returns:
        str: The extracted IPA or an error message.
    """
    word_for_url = word.lower().strip()
    
    # set the URL 
    if language == 'it':
        url = f"https://www.collinsdictionary.com/dictionary/italian-english/{word_for_url}"
    if language == 'de':
        url = f"https://www.collinsdictionary.com/dictionary/german-english/{word_for_url}"
    
    # 1. Configure Chrome Options
    chrome_options = Options()
    # Run the browser in headless mode (no visible GUI)
    chrome_options.add_argument("--headless")
    # Recommended to prevent stability issues in headless mode
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    # Spoof the User-Agent (good practice, even if the browser itself handles most checks)
    chrome_options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    )

    try:
        # 2. Setup the WebDriver
        # Automatically downloads and manages the correct ChromeDriver executable
        driver_service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=driver_service, options=chrome_options)

        # 3. Navigate to the URL
        driver.get(url)
        
        # IMPORTANT: Wait for the page to fully load and JavaScript challenges to resolve
        # A simple time.sleep is often necessary for dynamic sites
        time.sleep(1) 

        # 4. Extract the IPA
        
        try:
            # Locate the element that contains the IPA transcription
            # Example CSS Selector: targeting the main entry and then a 'pron' span
            ipa_element = driver.find_element(By.CSS_SELECTOR, ".pron")
            
            # Get the text content of the element
            ipa_text = ipa_element.text.strip()
            
            if ipa_text:
                return ipa_text.strip('[]').strip()
            else:
                return "IPA Empty"

        except Exception as e:
            return f"IPA Not Found: {e}"

    except Exception as e:
        return f"Error setting up or running Selenium: {e}"

    finally:
        # 5. Crucial: Close the browser instance
        if 'driver' in locals():
            driver.quit()

def get_ipa(word, language='fr'):
    """
    Fetches the Larousse dictionary page for a word and extracts the IPA 
    by targeting the 'span' elements with the class 'Phonetique'.
    """
    # Larousse generally uses the singular/infinitive form in the URL.
    word_for_url = word.lower().strip()

    # set the URL for the Larousse French-English dictionary
    if language == 'fr':
        url = f"https://www.larousse.fr/dictionnaires/francais-anglais/{word_for_url}"
    elif language in ['de','it'] :
        return get_ipa_selenium(word, language=language)
    else:
        return "Unsupported language"
    
    try:
        # 1. Fetch the page content
        HEADERS = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=HEADERS)
        response.raise_for_status() 
        
        # 2. Parse the HTML
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 3. Target and concatenate the content of all 'Phonetique' spans
        
        # Find all span tags with the class "Phonetique"
        ipa_spans = soup.find_all('span', class_='Phonetique')
        
        if not ipa_spans:
            return "IPA Not Found"

        full_ipa = ""
        for span in ipa_spans:
            # Strip whitespace and append the text content
            if span.get_text(strip=True) not in full_ipa:
                full_ipa += span.get_text(strip=True)
            
        # The result might be something like "[beze]".
        return full_ipa if full_ipa else "IPA Empty"

    except requests.exceptions.HTTPError as e:
        if response.status_code == 404:
            return "Word not found"
        return f"HTTP Error: {e}"
    except Exception as e:
        return f"An error occurred: {e}"



def create_search_list(text, language='fr', ignore= None):
    """
    Processes text using the specified spaCy model, removing functional words 
    and returning a list of unique lemmas (dictionary forms).
    """
    # set model name
    if language == 'fr':
        model_name = 'fr_core_news_sm'
    elif language == 'de':
        model_name = 'de_core_news_sm'
    elif language == 'it':
        model_name = 'it_core_news_sm'
    else:
        print("Unsupported language for spaCy model.")
        return []

    try:
        # Load the specified language model (e.g., 'fr_core_news_sm')
        nlp = spacy.load(model_name)
    except OSError:
        print(f"Error: Language model '{model_name}' not found.")
        print(f"Please install it using: uv pip install {model_name.replace('_', '-')}")
        return []

    doc = nlp(text)
    search_words = [] 

    for token in doc:
        # Filter: Punctuation, Whitespace, Symbols, Numbers
        if token.is_punct or token.is_space or token.is_currency or token.like_num:
            continue

        # Filter: Stop Words (Articles, Pronouns, Prepositions, etc.)
        if ignore == 'stop' and token.is_stop:
            continue
        elif ignore == 'functional':
            if token.pos_ in {'DET', 'PRON', 'ADP', 'PART','CCONJ', 'SCONJ', 'AUX'}:
                continue
        elif ignore == 'small_words':
            if token.pos_ in {'DET', 'PRON', 'PART'}:
                continue
        
        # Filter: Tokens with no lemma or empty lemma
        if token.lemma_ and token.lemma_.lower() not in search_words:
            # Add the unique, lowercased lemma (dictionary form)
            search_words.append(token.lemma_.lower())

    return search_words

# loop through the list of words
def text_to_ipa(text, language='fr', ignore=None):
    # Create the search list
    words_to_search = create_search_list(text, language=language, ignore=ignore)

    results = []

    for word in words_to_search:
        ipa = get_ipa(word, language=language)
        results.append([word, ipa])

    return results
