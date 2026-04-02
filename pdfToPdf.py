from pathlib import Path
from paddleocr import PaddleOCR  
import json
import pymupdf
import argparse

image_dots_per_inch = 300
pdf_points_per_inch = 72
pixel_to_point_ratio = 1.0 * pdf_points_per_inch / image_dots_per_inch
clean_intermediate_pdf_text_files = {}
    
def main():
    argparser = argparse.ArgumentParser(description="Makes pdfs searchable using OCR. PDFs can be revised manually via file in intermediate directory.")
    argparser.add_argument("--no_ocr",help="Disables OCR Processing",action="store_true")
    argparser.add_argument("--no_pdf",help="Disables PDF Processing and Output",action="store_true")
    argparser.add_argument("--input","-i",help="Input Directory or File",type=str,default='./Input')
    argparser.add_argument("--output","-o",help="Output Directory for finished pdfs",type=str,default='./Output')
    argparser.add_argument("--intermediate","-m",help="Intermediate Directory for pdf creation artifacts",type=str,default='./Intermediate')
    argparser.add_argument("--reprocess_completed",help="Reprocess files in Input directory that are present in Output directory",action="store_true")
    args = argparser.parse_args()
    
    input_files = Path(args.input)
    if input_files.is_dir():
        input_files = list(filter(lambda file: file.is_file() and file.suffix == '.pdf',input_files.rglob('*')))
        if len(input_files) == 0:
            raise Exception("No valid pdfs in input directory: " + str(input_files))
    elif input_files.is_file() and input_files.suffix == '.pdf':
        input_files = [input_files]
    else:
        input_files = []
    if len(input_files) == 0:
        raise Exception("Input path is not a valid pdf: " + str(input_files))
    intermediate_directory = Path(args.intermediate)
    if not intermediate_directory.is_dir():
        raise Exception("Intermediate path is not a valid directory:" + str(intermediate_directory))
    output_directory = Path(args.output)
    if not output_directory.is_dir():
        raise Exception("Output path is not a valid directory: " + str(output_directory))
    
    if not args.reprocess_completed:
        output_files = list(filter(lambda file: file.is_file() and file.suffix == '.pdf',output_directory.rglob('*')))
        stripped_output_files = list(map(lambda file: file.parts[1:],output_files))
        filtered_input_files = []
        for file_number in range(0, len(input_files)):
            input_file = input_files[file_number]
            stripped_input_file = input_file.parts[1:]
            if stripped_input_file not in stripped_output_files:
                filtered_input_files.append(input_file)
        input_files = filtered_input_files
    
    if not args.no_ocr:
        process_ocr(input_files,intermediate_directory)
    if not args.no_pdf:
        process_pdf(input_files,intermediate_directory,output_directory)
    print('Done')

# directory - Pathlib Object of Target Directory
# file - Pathlib Object of Source File
# filename_addition - String addition to filename
# extension - String output file extension
# Returns string file path for file existing in directory with '-addition' added to name and specified extension
def notate_and_move_filename(directory,file,filename_addition,extension):
    return str(directory.joinpath(*file.parts[1:-1]).joinpath(file.stem + filename_addition + '.'  + extension))

# coords - Array of Integer Tuples in OCR Pixel Space
# height_points - Integer height of pdf in points
# Returns Array of Integer Tuples in pdf point space
def pixel_to_point_coords(pixel_coords):
    point_coords = []
    for pixel_coord in pixel_coords:
        x_pixels,y_pixels = pixel_coord
        x_points = round(x_pixels * pixel_to_point_ratio,1)
        y_points = round( y_pixels * pixel_to_point_ratio,1)
        point_coords.append([x_points,y_points])
    return point_coords

# input_files - Array of Path objects representing pdfs
# intermediate_directory - Path object for intermediate artifactory directory
# Performs OCR and creates intermediate artifacts
def process_ocr(input_files,intermediate_directory):

    ocr_pipeline = PaddleOCR(
        text_recognition_model_name="en_PP-OCRv5_mobile_rec",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=True,
        device="gpu"
    )

    for input_file in input_files:
        print('Processing OCR for ' + str(input_file))
        input_pdf = pymupdf.open(str(input_file))    
        intermediate_pdf_text = pymupdf.open()
        intermediate_pdf_visuals = pymupdf.open()
        intermediate_json = []
        for page_number in range(0, input_pdf.page_count):
            input_page = input_pdf[page_number]
            intermediate_png_filename = notate_and_move_filename(intermediate_directory,input_file,'-page-' + str(page_number),'png')
            intermediate_png = input_page.get_pixmap(dpi=image_dots_per_inch)
            Path(intermediate_png_filename).parent.mkdir(parents=True, exist_ok=True)
            intermediate_png.save(intermediate_png_filename)
            input_width_pixels = intermediate_png.width
            input_height_pixels = intermediate_png.height
            input_width_points = round(input_width_pixels * pixel_to_point_ratio,1)
            input_height_points = round(input_height_pixels * pixel_to_point_ratio,1)
            intermediate_pdf_text_page = intermediate_pdf_text.new_page(width=input_width_points,height=input_height_points)
            ocr_json = ocr_pipeline.predict(input=intermediate_png_filename)[0].json['res']
            intermediate_json.append(ocr_json)
            populate_intermediate_text_pdf_page(intermediate_pdf_text_page,ocr_json)
            intermediate_pdf_visuals.insert_pdf(input_pdf,from_page=page_number,to_page=page_number)
 
        intermediate_pdf_text_filename = notate_and_move_filename(intermediate_directory,input_file,'-text','pdf')
        intermediate_pdf_text.save(intermediate_pdf_text_filename)
        clean_intermediate_pdf_text_files[intermediate_pdf_text_filename] = True
        intermediate_pdf_visuals.save(notate_and_move_filename(intermediate_directory,input_file,'-visuals','pdf'))
        with open(notate_and_move_filename(intermediate_directory,input_file,'-json','json'),'w') as file:
            json.dump(intermediate_json,file,indent=4)

# input_files - Array of Path objects representing pdfs
# intermediate_directory - Path object for intermediate artifactory directory
# output_directory - Path object for output pdf directory
# Processes intermediate artifacts into searchable pdf(s)
def process_pdf(input_files,intermediate_directory,output_directory):
    for input_file in input_files:
        print('Processing PDF for ' + str(input_file))
        output_pdf = pymupdf.open()
        intermediate_pdf_visuals = pymupdf.open(notate_and_move_filename(intermediate_directory,input_file,'-visuals','pdf'))
        with open(notate_and_move_filename(intermediate_directory,input_file,'-json','json'),'r') as file:
            intermediate_json = json.load(file)
        intermediate_pdf_text_filename = notate_and_move_filename(intermediate_directory,input_file,'-text','pdf')
        if intermediate_pdf_text_filename in clean_intermediate_pdf_text_files and clean_intermediate_pdf_text_files[intermediate_pdf_text_filename] == True:
            intermediate_pdf_text = pymupdf.open(intermediate_pdf_text_filename)
        else:
            intermediate_pdf_text = pymupdf.open()
            old_intermediate_pdf_text = pymupdf.open(intermediate_pdf_text_filename)
            for page_number in range(0, old_intermediate_pdf_text.page_count):
                old_intermediate_pdf_text_page = old_intermediate_pdf_text[page_number]
                page_width_points = old_intermediate_pdf_text_page.rect.width
                page_height_points = old_intermediate_pdf_text_page.rect.height
                intermediate_pdf_text_page = intermediate_pdf_text.new_page(width=page_width_points,height=page_height_points)
                page_ocr_json = intermediate_json[page_number]
                populate_intermediate_text_pdf_page(intermediate_pdf_text_page,page_ocr_json)
        for page_number in range(0, intermediate_pdf_visuals.page_count):
            output_pdf.insert_pdf(intermediate_pdf_visuals,from_page=page_number,to_page=page_number)
            output_page = output_pdf[page_number]
            output_page.show_pdf_page(output_page.rect,intermediate_pdf_text,pno=page_number,overlay=False)
        output_pdf_filename = notate_and_move_filename(output_directory,input_file,'','pdf')
        Path(output_pdf_filename).parent.mkdir(parents=True, exist_ok=True)
        output_pdf.save(output_pdf_filename)
    
# intermediate_pdf_text_page - pymupdf Page object appropriately sized
# ocr_json - JSON object in PaddleOCR output format for single page
# Populates pymupdf page with text from PaddleOCR output in appropriate size and place
def populate_intermediate_text_pdf_page(intermediate_pdf_text_page,ocr_json):
    for text_item_number in range(0,len(ocr_json["rec_polys"])):
        point_coords = pixel_to_point_coords(ocr_json["rec_polys"][text_item_number])
        x0,y0 = point_coords[0]
        x1,y1 = point_coords[1]
        x2,y2 = point_coords[2]
        x3,y3 = point_coords[3]
        #Top left is origin
        x_center = round((x0+x1+x2+x3)/4,1)
        y_center = round((y0+y1+y2+y3)/4,1)
        text_width = round(max(x1-x0,x3-x2),1)
        text_height = round(max(y2-y0,y3-y1),1)
        x_lower_left = round(x_center - text_width/2,1)
        y_lower_left = round(y_center + text_height/2,1)
        text = ocr_json["rec_texts"][text_item_number]
        font_name = "Times-Roman"
        font = pymupdf.Font(font_name)
        font_size_points = round(text_width/font.text_length(text, fontsize=1),1) if len(text) != 0 else 1
        intermediate_pdf_text_page.insert_text(pymupdf.Point(x_lower_left, y_lower_left),text,fontname=font_name,fontsize=font_size_points)


main()