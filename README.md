# Description
Python script to convert pdfs into searchable and selectable forms. Utilizes PaddleOCR to perform AI character analysis and PyMuPDF to parse input pdfs, create intermediate images, and output resultant pdfs.

# Requirements 
1. Python3
1. [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR)
1. Python Packages via `pip install -r requirements.txt`


# Script CLI
```
usage: pdfToPdf.py [-h] [--no_ocr] [--no_pdf] [--input INPUT] [--output OUTPUT] [--intermediate INTERMEDIATE] [--reprocess_completed]

Makes pdfs searchable using OCR. PDFs can be revised manually via file in intermediate directory.

options:
  -h, --help            show this help message and exit
  --no_ocr              Disables OCR Processing
  --no_pdf              Disables PDF Processing and Output
  --input, -i INPUT     Input Directory or File
  --output, -o OUTPUT   Output Directory for finished pdfs
  --intermediate, -m INTERMEDIATE
                        Intermediate Directory for pdf creation artifacts
  --reprocess_completed
                        Reprocess files in Input directory that are present in Output directory
```
