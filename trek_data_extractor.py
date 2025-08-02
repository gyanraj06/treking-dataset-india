import os
import re
import json
import pandas as pd
from bs4 import BeautifulSoup
import glob

def extract_json_data(html_content):
    """Extract structured JSON data from HTML content"""
    data = {}
    
    # Find JSON-like patterns in the HTML
    json_patterns = [
        r'"difficulty":\s*(\[{[^}]+}\])',
        r'"duration":\s*(\[{[^}]+}\])',
        r'"altitude":\s*(\[{[^}]+}\])',
        r'"age":\s*(\[{[^}]+}\])',
        r'"trek_title":\s*"([^"]*)"'
    ]
    
    for pattern in json_patterns:
        match = re.search(pattern, html_content)
        if match:
            field_name = pattern.split('"')[1]
            try:
                if field_name == 'trek_title':
                    data[field_name] = match.group(1)
                else:
                    json_data = json.loads(match.group(1))
                    if json_data and len(json_data) > 0:
                        data[field_name] = json_data[0].get('text', '')
            except:
                data[field_name] = match.group(1) if match.group(1) else ''
    
    return data

def extract_text_patterns(html_content):
    """Extract data using text patterns"""
    data = {}
    
    # Distance patterns
    distance_patterns = [
        r'(?:Trek\s+)?Distance:\s*([0-9.]+)\s*(?:km|kilometres?)',
        r'Distance:\s*([0-9.]+)\s*(?:km|kilometres?)'
    ]
    
    # Duration patterns  
    duration_patterns = [
        r'(?:Trek\s+)?Duration:\s*([0-9.-]+(?:\s*[-–]\s*[0-9.]+)?)\s*(?:hours?|hrs)',
        r'Time\s+taken:\s*([0-9.-]+(?:\s*[-–]\s*[0-9.]+)?)\s*(?:hours?|hrs)'
    ]
    
    # Altitude patterns
    altitude_patterns = [
        r'Altitude:\s*([0-9,]+)\s*ft',
        r'(?:Maximum\s+)?Altitude:\s*([0-9,]+)\s*ft'
    ]
    
    # Water source patterns
    water_patterns = [
        r'Water\s+sources?:\s*([^"]*?)(?:\"|$)',
        r'Water\s+availability:\s*([^"]*?)(?:\"|$)'
    ]
    
    # Gradient/Difficulty patterns
    gradient_patterns = [
        r'Trek\s+gradient:\s*([^"]*?)(?:\"|$)',
        r'Difficulty:\s*([^"]*?)(?:\"|$)'
    ]
    
    # Extract distance
    for pattern in distance_patterns:
        match = re.search(pattern, html_content, re.IGNORECASE)
        if match:
            data['trek_distance_km'] = match.group(1)
            break
    
    # Extract duration
    for pattern in duration_patterns:
        match = re.search(pattern, html_content, re.IGNORECASE)
        if match:
            data['trek_duration_hours'] = match.group(1)
            break
    
    # Extract altitude
    for pattern in altitude_patterns:
        match = re.search(pattern, html_content, re.IGNORECASE)
        if match:
            data['max_altitude_ft'] = match.group(1).replace(',', '')
            break
    
    # Extract water sources
    for pattern in water_patterns:
        match = re.search(pattern, html_content, re.IGNORECASE)
        if match:
            data['water_sources'] = match.group(1).strip()
            break
    
    # Extract gradient/difficulty
    for pattern in gradient_patterns:
        match = re.search(pattern, html_content, re.IGNORECASE)
        if match:
            data['trek_gradient'] = match.group(1).strip()
            break
    
    return data

def extract_title_from_html(html_content):
    """Extract title from HTML content"""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        title_tag = soup.find('title')
        if title_tag:
            return title_tag.get_text().strip()
    except:
        pass
    
    # Fallback to regex
    title_match = re.search(r'<title[^>]*>([^<]*)</title>', html_content, re.IGNORECASE)
    if title_match:
        return title_match.group(1).strip()
    
    return ''

def process_trek_file(file_path):
    """Process a single trek file and extract data"""
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        # Extract filename without extension
        filename = os.path.basename(file_path).replace('.txt', '')
        
        # Extract data using different methods
        json_data = extract_json_data(content)
        text_data = extract_text_patterns(content)
        title = extract_title_from_html(content)
        
        # Combine all data
        trek_data = {
            'filename': filename,
            'trek_name': title or json_data.get('trek_title', filename.replace('-', ' ').title()),
            'difficulty_level': json_data.get('difficulty', ''),
            'duration_days': json_data.get('duration', ''),
            'max_altitude_ft': text_data.get('max_altitude_ft', json_data.get('altitude', '')),
            'age_limit': json_data.get('age', ''),
            'trek_distance_km': text_data.get('trek_distance_km', ''),
            'trek_duration_hours': text_data.get('trek_duration_hours', ''),
            'trek_gradient': text_data.get('trek_gradient', ''),
            'water_sources': text_data.get('water_sources', '')
        }
        
        return trek_data
        
    except Exception as e:
        print(f"Error processing {file_path}: {str(e)}")
        return None

def main():
    """Main function to process all trek files and create Excel"""
    
    # Get all txt files from dataset folder
    dataset_folder = 'dataset'
    trek_files = glob.glob(os.path.join(dataset_folder, '*.txt'))
    
    print(f"Found {len(trek_files)} trek files to process...")
    
    # Process all files
    all_trek_data = []
    processed_count = 0
    
    for file_path in trek_files:
        print(f"Processing: {os.path.basename(file_path)}")
        trek_data = process_trek_file(file_path)
        
        if trek_data:
            all_trek_data.append(trek_data)
            processed_count += 1
        
        # Progress indicator
        if processed_count % 10 == 0:
            print(f"Processed {processed_count} files...")
    
    print(f"\nSuccessfully processed {len(all_trek_data)} trek files")
    
    # Create DataFrame
    df = pd.DataFrame(all_trek_data)
    
    # Clean and standardize data
    print("Cleaning and standardizing data...")
    
    # Clean altitude data (remove commas, extract numbers)
    df['max_altitude_ft'] = df['max_altitude_ft'].astype(str).str.replace(',', '').str.extract(r'(\d+)')[0]
    
    # Clean distance data
    df['trek_distance_km'] = df['trek_distance_km'].astype(str).str.extract(r'([0-9.]+)')[0]
    
    # Clean duration data
    df['trek_duration_hours'] = df['trek_duration_hours'].astype(str).str.extract(r'([0-9.]+)')[0]
    
    # Replace empty strings with 'Not Available'
    df = df.fillna('Not Available')
    df = df.replace('', 'Not Available')
    
    # Reorder columns for better readability
    column_order = [
        'filename', 'trek_name', 'difficulty_level', 'duration_days', 
        'max_altitude_ft', 'age_limit', 'trek_distance_km', 
        'trek_duration_hours', 'trek_gradient', 'water_sources'
    ]
    
    df = df[column_order]
    
    # Save to Excel
    output_file = 'trek_data_complete.xlsx'
    print(f"Saving data to {output_file}...")
    
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Trek_Data', index=False)
        
        # Get the workbook and worksheet
        workbook = writer.book
        worksheet = writer.sheets['Trek_Data']
        
        # Auto-adjust column widths
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width
    
    print(f"\n✅ Excel file created successfully: {output_file}")
    print(f"📊 Total treks processed: {len(df)}")
    print(f"📋 Columns: {', '.join(df.columns)}")
    
    # Display summary statistics
    print("\n📈 Summary Statistics:")
    print(f"- Files with difficulty data: {len(df[df['difficulty_level'] != 'Not Available'])}")
    print(f"- Files with altitude data: {len(df[df['max_altitude_ft'] != 'Not Available'])}")
    print(f"- Files with distance data: {len(df[df['trek_distance_km'] != 'Not Available'])}")
    print(f"- Files with duration data: {len(df[df['trek_duration_hours'] != 'Not Available'])}")
    
    return df

if __name__ == "__main__":
    # Install required packages if not available
    try:
        import pandas as pd
        import openpyxl
        from bs4 import BeautifulSoup
    except ImportError as e:
        print(f"Missing required package: {e}")
        print("Please install required packages:")
        print("pip install pandas openpyxl beautifulsoup4")
        exit(1)
    
    main()