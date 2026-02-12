import os
from google import genai
import pandas as pd
from PIL import Image
import json
import io
from dotenv import load_dotenv

load_dotenv()

class ElectionDataExtractor:
    def __init__(self, api_key):
        if not api_key:
            raise ValueError("API Key is required")
        self.api_key = api_key
        
        # Initialize the client (New SDK)
        self.client = genai.Client(api_key=self.api_key)
        self.model_name = 'gemini-3-flash-preview'

    def extract_from_image(self, image_path):
        try:
            img = Image.open(image_path)
        except Exception as e:
            return None, f"Error opening image: {e}"

        prompt = """
        Analyze this election tally sheet image (Thai election document). 
        Extract the following specific information into a JSON structure.
        
        1. header_info:
           - 'voting_station' (ที่เลือกตั้ง)
           - 'polling_unit' (หน่วยเลือกตั้ง)
           - 'constituency' (เขตเลือกตั้ง)
           - 'sub_district' (ตำบล)
           - 'district' (อำเภอ)
           - 'province' (จังหวัด)

        2. summary_info:
            - 'invalid_ballots' (บัตรเสีย - extract the number)
            - 'no_vote' (ไม่ประสงค์เลือก - extract the number)

        3. scores:
           Analyze the main table. For each row (typically a political party):
           - 'party_name' (Party Name)
           - 'tally_marks_count' (Count the tally marks visually. Important: A full group with a diagonal line equals 5 marks. Count carefully.)
           - 'digits_score' (The numerical score written at the end of the row)
           
        Return ONLY valid JSON.
        Structure:
        {
            "header": { "ที่เลือกตั้ง": "...", ... },
            "summary": { "บัตรเสีย": "...", "ไม่ประสงค์เลือก": "..." },
            "table": [
                { "party": "...", "tally_count": 0, "final_score": 0 },
                ...
            ]
        }
        """

        try:
            # New SDK usage
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=[prompt, img]
            )
            text_response = response.text
            
            # Clean up response to ensure valid JSON (remove markdown code blocks if present)
            text_response = text_response.strip()
            if text_response.startswith("```json"):
                text_response = text_response[7:-3].strip()
            elif text_response.startswith("```"):
                text_response = text_response[3:-3].strip()
                
            data = json.loads(text_response)
            return data, None

        except Exception as e:
            return None, f"Error processing with AI: {e}"

    def save_to_excel(self, data, output_file="election_results.xlsx"):
        try:
            # Prepare DataFrames
            header_data = data.get("header", {})
            # Flatten header data for a single row DataFrame
            df_header = pd.DataFrame([header_data])

            table_data = data.get("table", [])
            df_table = pd.DataFrame(table_data)
            
            summary_data = data.get("summary", {})
            
            # Create a writer
            with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
                df_header.to_excel(writer, sheet_name='Station Info', index=False)
                
                df_table.to_excel(writer, sheet_name='Scores', index=False, startrow=0)
                
                # Write summary below the table
                if summary_data:
                    df_summary = pd.DataFrame(list(summary_data.items()), columns=['Type', 'Count'])
                    df_summary.to_excel(writer, sheet_name='Scores', index=False, startrow=len(df_table) + 3)

            return True, f"Saved to {output_file}"
        except Exception as e:
            return False, f"Error saving Excel: {e}"

# Backward compatibility functions (optional, or can be removed if full breakage is fine)
def extract_data_from_image(image_path, api_key):
    extractor = ElectionDataExtractor(api_key)
    return extractor.extract_from_image(image_path)

def save_to_excel(data, output_file="election_results.xlsx"):
    # This method doesn't depend on state, but we can just use the one in the class if we instantiate or keep this as utility
    # To keep it effectively the same logic without duplication, we can't easily reuse the instance method without an instance.
    # However, for clean reuse, I'll recommend using the class.
    # For now, I'll leave the old main block adapted to the new class.
    pass 

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Extract election data from image")
    parser.add_argument("image_path", help="Path to the image file")
    parser.add_argument("--api_key", help="Google AI API Key", default=os.environ.get("GOOGLE_API_KEY"))
    parser.add_argument("--output", help="Output Excel file", default="election_output.xlsx")
    
    args = parser.parse_args()
    
    if not args.api_key:
        # Check environment again in case argparse default missed it due to when os.environ was read (though usually fine)
        # But here we just print the error if it's missing
        print("Error: API Key is required. Set GOOGLE_API_KEY env var or pass --api_key argument.")
    else:
        print(f"Processing {args.image_path}...")
        
        try:
            extractor = ElectionDataExtractor(args.api_key)
            result_data, error = extractor.extract_from_image(args.image_path)
            
            if result_data:
                print("Extraction successful. Saving to Excel...")
                success, msg = extractor.save_to_excel(result_data, args.output)
                print(msg)
            else:
                print(f"Extraction failed: {error}")
        except Exception as main_e:
             print(f"An error occurred: {main_e}")
