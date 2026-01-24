from pathlib import Path
from paddleocr import PaddleOCR  
from pypdf import PdfWriter, PdfReader
from reportlab.pdfgen import canvas
import json

def main():
    input_directory = Path('./Input')
    output_directory = Path("./Output")
    intermediate_directory = Path("./Intermediate")

    ocr_pipeline = PaddleOCR(
        text_recognition_model_name="en_PP-OCRv5_mobile_rec",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=True,
        device="gpu"
    )

    for input_file in input_directory.iterdir():
        if not input_file.is_file() or not input_file.suffix == '.pdf':
            continue
        ocr_output = ocr_pipeline.predict(input=str(input_file))
        pypdf_input_pdf = PdfReader(input_file)
        intermediate_pdf_text = canvas.Canvas(notate_and_move_filename(intermediate_directory,input_file,'-text','pdf'))
        intermediate_pdf_visuals = PdfWriter()
        intermediate_json = []
        for page_number in range(0, len(ocr_output)):
            input_page = pypdf_input_pdf.pages[page_number]
            input_width_points = input_page.mediabox.width
            input_height_points = input_page.mediabox.height
            intermediate_pdf_text.setPageSize((input_width_points,input_height_points))
            ocr_json = ocr_output[page_number].json['res']
            intermediate_json.append(ocr_json)
            
            for text_item_number in range(0,len(ocr_json["rec_polys"])):
                point_coords = pixel_to_point_coords(ocr_json["rec_polys"][text_item_number],input_height_points)
                x0,y0 = point_coords[0]
                x1,y1 = point_coords[1]
                x2,y2 = point_coords[2]
                x3,y3 = point_coords[3]
                x_center = round((x0+x1+x2+x3)/4,1)
                y_center = round((y0+y1+y2+y3)/4,1)
                text_width = max(x1-x0,x3-x2)
                text_height = max(y0-y2,y1-y3)
                x_lower_left = x_center - round(text_width/2,1)
                y_lower_left = y_center - round(text_height/2,1)
                text = ocr_json["rec_texts"][text_item_number]
                font_x_height_fraction = .45 #Ratio of height of lowercase x to em square in Times New Roman
                font_size_points = round(font_x_height_fraction * (text_height + text_width/len(text)),1)
                #intermediate_pdf_text.getAvailableFonts() #List available fonts
                font_name = "Times-Roman"
                intermediate_pdf_text.setFont(font_name,font_size_points)
                intermediate_pdf_text.drawString(x_lower_left,y_lower_left,text)

            intermediate_pdf_text.showPage()
            intermediate_pdf_visuals.append(pypdf_input_pdf, pages=(page_number,page_number+1))
        intermediate_pdf_text.save()
        intermediate_pdf_visuals.write(notate_and_move_filename(intermediate_directory,input_file,'-visuals','pdf'))
        with open(notate_and_move_filename(intermediate_directory,input_file,'-json','json'),'w') as file:
            json.dump(intermediate_json,file,indent=4)

# directory - Pathlib Object of Target Directory
# file - Pathlib Object of Source File
# filename_addition - String addition to filename
# extension - String output file extension
# Returns string file path for file existing in directory with '-addition' added to name and specified extension
def notate_and_move_filename(directory,file,filename_addition,extension):
    return str(directory.joinpath(file.stem + '-' + filename_addition + '.'  + extension))

# coords - Array of Integer Tuples in OCR Pixel Space
# height_points - Integer height of pdf in points
# Returns Array of Integer Tuples in pdf point space
def pixel_to_point_coords(pixel_coords, height_points):
    pdf_points_per_inch = 72
    image_dots_per_inch = 300
    pixel_to_point_ratio = 1.0 * pdf_points_per_inch / image_dots_per_inch
    point_coords = []
    for pixel_coord in pixel_coords:
        x_pixels,y_pixels = pixel_coord
        x_points = round(x_pixels * pixel_to_point_ratio,1)
        # OCR Origin is top left, pdf Origin is bottom left
        y_points = round(height_points - ( y_pixels * pixel_to_point_ratio ),1)
        point_coords.append([x_points,y_points])
    return point_coords

main()