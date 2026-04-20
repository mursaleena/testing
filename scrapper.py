import requests
from bs4 import BeautifulSoup
import csv
import os
import time
from urllib.parse import urljoin

class ASLScraper:
    def __init__(self, output_dir='asl_dataset'):
        self.base_url = 'https://www.signasl.org'
        self.search_url = f'{self.base_url}/sign/'
        self.output_dir = output_dir
        self.videos_dir = os.path.join(output_dir, 'videos')
        self.csv_path = os.path.join(output_dir, 'dataset.csv')
        
        # Create directories
        os.makedirs(self.videos_dir, exist_ok=True)
        
    def search_word(self, word):
        """Search for a word and get video URL"""
        try:
            # Format the search URL
            search_page = f'{self.search_url}{word.lower().replace(" ", "-")}'
            
            print(f"Searching for: {word}")
            response = requests.get(search_page, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find video element - adjust selectors based on actual website structure
            video_tag = soup.find('video')
            if video_tag:
                source = video_tag.find('source')
                if source and source.get('src'):
                    video_url = source['src']
                    if not video_url.startswith('http'):
                        video_url = urljoin(self.base_url, video_url)
                    return video_url
            
            # Alternative: look for direct video links
            video_links = soup.find_all('a', href=lambda x: x and ('.mp4' in x or '.webm' in x))
            if video_links:
                video_url = video_links[0]['href']
                if not video_url.startswith('http'):
                    video_url = urljoin(self.base_url, video_url)
                return video_url
                
            print(f"No video found for: {word}")
            return None
            
        except Exception as e:
            print(f"Error searching for {word}: {e}")
            return None
    
    def download_video(self, video_url, word):
        """Download video and save with word name"""
        try:
            video_filename = f"{word.replace(' ', '_').lower()}.mp4"
            video_path = os.path.join(self.videos_dir, video_filename)
            
            # Skip if already downloaded
            if os.path.exists(video_path):
                print(f"Video already exists: {video_filename}")
                return video_filename
            
            print(f"Downloading video for: {word}")
            response = requests.get(video_url, stream=True, timeout=30)
            response.raise_for_status()
            
            with open(video_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            print(f"Downloaded: {video_filename}")
            return video_filename
            
        except Exception as e:
            print(f"Error downloading video for {word}: {e}")
            return None
    
    def scrape_words(self, word_list):
        """Scrape videos for a list of words"""
        results = []
        
        for i, word in enumerate(word_list, 1):
            print(f"\n[{i}/{len(word_list)}] Processing: {word}")
            
            # Search for video URL
            video_url = self.search_word(word)
            
            if video_url:
                # Download video
                video_filename = self.download_video(video_url, word)
                
                if video_filename:
                    results.append({
                        'word': word,
                        'video_info': video_filename
                    })
            
            # Be polite - add delay between requests
            time.sleep(2)
        
        return results
    
    def save_to_csv(self, results):
        """Save results to CSV file"""
        with open(self.csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['word', 'video_info'])
            writer.writeheader()
            writer.writerows(results)
        
        print(f"\nDataset saved to: {self.csv_path}")
        print(f"Total videos downloaded: {len(results)}")

    def load_words_from_file(self, filepath):
        """Load words from a text file (one word per line)"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                # Read lines, strip whitespace, and filter out empty lines
                words = [line.strip() for line in f if line.strip()]
            print(f"Loaded {len(words)} words from {filepath}")
            return words
        except FileNotFoundError:
            print(f"Error: File '{filepath}' not found!")
            return []
        except Exception as e:
            print(f"Error reading file: {e}")
            return []

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='ASL Video Scraper')
    parser.add_argument('-f', '--file', type=str, default='words.txt',
                        help='Path to text file containing words (one per line)')
    parser.add_argument('-o', '--output', type=str, default='asl_dataset',
                        help='Output directory for dataset')
    
    args = parser.parse_args()
    
    # Create scraper instance
    scraper = ASLScraper(output_dir=args.output)
    
    # Load words from file
    word_list = scraper.load_words_from_file(args.file)
    
    if not word_list:
        print("\nNo words to process. Creating sample words.txt file...")
        # Create a sample file if it doesn't exist
        sample_words = [
            'hello', 'thank you', 'please', 'sorry', 'yes', 'no',
            'help', 'water', 'food', 'family', 'friend', 'love',
            'happy', 'sad', 'good', 'bad', 'morning', 'night',
            'today', 'tomorrow', 'welcome', 'goodbye', 'how',
            'what', 'where', 'when', 'why', 'who', 'mother',
            'father', 'brother', 'sister', 'baby', 'child',
            'man', 'woman', 'boy', 'girl', 'name', 'color',
            'number', 'time', 'day', 'week', 'month', 'year',
            'eat', 'drink', 'sleep', 'work', 'play', 'learn'
        ]
        with open('words.txt', 'w', encoding='utf-8') as f:
            f.write('\n'.join(sample_words))
        print(f"Created 'words.txt' with {len(sample_words)} sample words.")
        print("Please edit this file to add your full ASL dictionary, then run the scraper again.")
        return
    
    print(f"\nStarting to scrape {len(word_list)} words...")
    print("This may take a while. Progress will be shown below.\n")
    
    # Scrape videos
    results = scraper.scrape_words(word_list)
    
    # Save to CSV
    if results:
        scraper.save_to_csv(results)
        print(f"\n✓ Success! Downloaded {len(results)} out of {len(word_list)} videos.")
    else:
        print("No videos were downloaded.")

if __name__ == '__main__':
    main()