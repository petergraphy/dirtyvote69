import os
import argparse
from extract_election_data import ElectionDataExtractor
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GOOGLE_AI_API")

def sanitize_filename(text):
    # Keep alphanumeric characters (including Thai), spaces, underscores, and dashes
    return "".join([c for c in text if c.isalnum() or c in (' ', '_', '-')]).strip().replace(' ', '_')

def process_folder(folder_path, output_folder):
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    try:
        extractor = ElectionDataExtractor(api_key=api_key)
    except ValueError as e:
        print(f"Error initializing extractor: {e}")
        return

    valid_extensions = ('.jpg', '.jpeg', '.png', '.bmp', '.tiff')
    
    # Iterate through files in the folder
    for filename in os.listdir(folder_path):
        if filename.lower().endswith(valid_extensions):
            image_path = os.path.join(folder_path, filename)
            print(f"Processing {filename}...")
            
            data, error = extractor.extract_from_image(image_path)
            
            if data:
                header = data.get('header', {})
                # Extract fields for filename
                # Default to 'Unknown' if key is missing or empty
                province = header.get('จังหวัด') or 'Unknown'
                constituency = header.get('เขตเลือกตั้ง') or 'Unknown'
                polling_unit = header.get('หน่วยเลือกตั้ง') or 'Unknown'
                
                # Sanitize to ensure valid filename
                s_province = sanitize_filename(str(province))
                s_constituency = sanitize_filename(str(constituency))
                s_polling_unit = sanitize_filename(str(polling_unit))
                
                # Format: province_constituency_polling_unit.xlsx
                new_filename = f"{s_province}_{s_constituency}_{s_polling_unit}.xlsx"
                output_path = os.path.join(output_folder, new_filename)
                
                # Handle duplicates by appending a counter
                base, ext = os.path.splitext(new_filename)
                counter = 1
                while os.path.exists(output_path):
                     output_path = os.path.join(output_folder, f"{base}_{counter}{ext}")
                     counter += 1

                success, msg = extractor.save_to_excel(data, output_path)
                print(f"  -> {msg}")
            else:
                print(f"  -> Failed to extract: {error}")

folder = "C:\\Users\\likitkererat\\OneDrive - United Nations\\Documents\\DirtyVoting"
output = os.path.join(folder, "results")
process_folder(folder, output)

'''
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Process all election images in a folder")
    parser.add_argument("folder_path", help="Folder containing images")
    parser.add_argument("--output", help="Output folder usually", default="results")
    
    args = parser.parse_args()
    process_folder(args.folder_path, args.output)
'''
