import pymupdf
import re
import os
import time
import base64
from openai  import OpenAI
from pathlib import Path
from dotenv  import load_dotenv
from art     import text2art

#################################################
#############  pdf2base64 function  #############
#################################################

def pdf2doc(PDF):
    # Document Mapping
    document        = pymupdf.open(PDF)
    total_doc_pages = len(document)
    
    return document, total_doc_pages

##################################################
##################  doc2base64  ##################
##################################################

def doc2base64(document, DPI):
    # PDF page converts to PNG
    pic = document.get_pixmap(dpi = DPI, colorspace = pymupdf.csRGB)

    # Raw pixels to PNG format
    pic_bytes = pic.tobytes("png")

    #Encode from Binary to Base64
    base64_pic = base64.b64encode(pic_bytes)

    # Decode to UTF-8
    base64_string = base64_pic.decode("utf-8")

    return base64_string

##################################################
###############  save2md function  ###############
##################################################

def save2md(document, filename):

    with open(f"{Path(filename).stem}.md", "a", encoding = "utf-8") as final_markdown:
        final_markdown.write(document)

###################################################
##################  API Connect  ##################
###################################################

def api_connect(url, api_key, model, document, dpi, page_count, page):

    # Conencting with the API
    client = OpenAI(base_url = url, api_key  = api_key)
    
    # Timer
    start_time = time.time()

    print(f"Page {page + 1}/{page_count} scan in proccess . . .")

    # Base 64 String
    string = doc2base64(document = document[page], DPI = dpi)

    response_OCR = client.chat.completions.create(
        model       = model,
        messages    = [
            {
                "role": "system",
                "content": (
                    "You are an expert document OCR analyst. Your sole mission is to extract the text "
                    "from the provided images with 100% accuracy, faithfully preserving its original structure, "
                    "paragraphs, and formatting.\n\n"
                    "**CRITICAL RULES:**\n"
                    "1. DO NOT translate the text. Extract it exactly in its ORIGINAL language.\n"
                    "2. Do not add your own comments, introductions, or explanations. Output ONLY the extracted text.\n"
                    "3. Do not enclose the output in Markdown code blocks (```). Return pure, raw Markdown text.\n"
                    "4. If the image is completely empty or contains no text, output ONLY this exact string: <!-- Page Empty -->\n"
                    "5. When encountering mathematical equations, formulas, or symbols, you MUST format them strictly using LaTeX. Use `$` or '$$' appropriately where needed.\n"
                    "6. When encountering URLs or web links, you MUST format them as clickable HTML tags (e.g., `<a href=\"URL\">URL</a>`).\n"
                    "7. When encountering Images, Graphics, Signatures, Stamps, Graphs and anything that is not necessarily text or characters, "
                    "try to describe it. If you can not describe it, ignore it.\n\n"
                    "**MARKDOWN FORMATTING:**\n"
                    "Use standard Markdown tools (bold, italics, tables, lists, `#` headers) exclusively "
                    "to visually and structurally replicate the original document as closely as possible."
                )
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Extract the text from this document image following the system rules."
                    },
                    {
                        "type"      : "image_url",
                        "image_url" : {
                            "url"    : f"data:image/png;base64,{string}",
                            "detail" : "high"
                            }
                    }
                ]
            }
        ],
        temperature       = 0.2
    )
    # Time
    end_time  = time.time()

    # Totel Seconds for one page OCR
    total_sec = end_time - start_time
  
    print(f"API time: {total_sec:.1f} seconds")

    # API Response stored as text
    markdown_text     = response_OCR.choices[0].message.content

    # Total Prompt & Completion Tokens
    prompt_tokens     = response_OCR.usage.prompt_tokens
    completion_tokens = response_OCR.usage.completion_tokens
    total_tokens      = response_OCR.usage.total_tokens

    print(f"Prompt Tokens:   {prompt_tokens}")
    print(f"Response Tokens: {completion_tokens}")
    print(f"Total Tokens:    {total_tokens}")

    # Header, Footer and page count
    page_num          = f"{page + 1}"
    header            = f"<!--  Page {page_num}  -->"
    footer            = f"<!-- End of {page_num} -->"

    # Full page content construction
    full_page_content = f"{header}\n\n{markdown_text}\n\n{footer}\n\n"

    print(". . . done\n")

    return full_page_content

###################################################
#############  ocr_function function  #############
###################################################

# Inputs the base64 string, as long as the total pdf pages and sents them to the API.
# Outputs the pdf as a string

def ocr_function(pdf, dpi, url, api_key, model):

    document, page_count = pdf2doc(PDF = pdf)

    # Initializes the markdown file
    with open(f"{Path(pdf).stem}.md", "w", encoding = "utf-8") as final_markdown:
        pass

    # Prints the model that used for OCR on top of the Markdown
    picked_model     = f"<!--  File:  {Path(pdf).stem}.md  -->\n<!--  Model:  {model}  -->\n<!--  DPI:  {dpi}  -->\n\n"
    save2md(document = picked_model, filename = pdf)

    for page in range(page_count):

        full_page_content = api_connect(url        = url,
                                        api_key    = api_key,
                                        model      = model,
                                        document   = document,
                                        dpi        = dpi,
                                        page_count = page_count,
                                        page       = page
                                    )

        save2md(document = full_page_content, filename = pdf)

    document.close()



##################################################
##################### pdf2md #####################
##################################################

# Final function that containse all of the above

def pdf2md(pdf, dpi, url, api_key, model):
    start_time = time.time() 

    ocr_function(pdf = pdf, dpi = dpi, url = url, api_key = api_key, model = model)

    end_time       = time.time()

    time_2_convert = end_time - start_time
    minutes        = int(time_2_convert // 60) # How many "60"s fit inside time_2_convert
    seconds        = int(time_2_convert % 60)  # Mod(60)

    print(f"Conversion took {minutes}:{seconds:02d}\n")

#################################################
##################  API Picker ##################
#################################################

def api_picker():

    # This list contains the parameters for the Local Model as well as Google's APIs
    # Kinda arbitrary. I plan to make it less hard coded in the future.
    # You may add your favorite API here.
    api_list = [
        {
            "provider" : "Local",
            "url"      : "http://127.0.0.1:1234/v1",
            "model"    : "local-model",
            "api_key"  : "lm-studio"
        },
        {
            "provider" : "Google",
            "url"      : "https://generativelanguage.googleapis.com/v1beta/openai/",
            "model"    : [
                "gemini-3.5-flash-lite",
                "gemini-3.1-flash-lite",
                "gemma-4-31b-it",
                "gemma-4-26b-a4b-it",
                "gemini-3.6-flash",
                "gemini-3.5-flash",
                "gemini-3-flash-preview",
                "gemini-2.5-flash-lite",
                "gemini-3.1-pro-preview"
                ],
            "api_key"  : "empty"
        }

    ]
    user_error = True
    while (user_error == True):

        ###  Available APIs in this session ###
        print("Available API providers")

        for index, selected_api in enumerate(api_list):
            print(f"[ {index + 1} ] {selected_api['provider']}")

        # User Input for API picking
        user_input_for_api = input("\nPick a number to choose your API\n")

        try:
            user_input_for_api = int(user_input_for_api)

            if user_input_for_api >= 1 and user_input_for_api <= index + 1:
                # Picked API
                picked_api = api_list[user_input_for_api - 1]

                # User picked a ligal number
                user_error = False
            else:
                print(f"You must pick between 1 and {index + 1}\n")

        except ValueError:
            print("Something went wrong. Try again\n")

    ###  Model Picker  ###
    if isinstance(picked_api["model"], list):

        user_error = True
        while (user_error == True):

            print(f"Available Models for {picked_api['provider']} API\n")
            models_to_pick = picked_api["model"]

            for index, model_name in enumerate(models_to_pick):
                print(f"[ {index + 1} ] {model_name}")

            # User input for model pick
            user_input_for_model = input("\nPick a number to choose your model\n")

            try:
                user_input_for_model = int(user_input_for_model)

                if user_input_for_model >= 1 and user_input_for_model <= index + 1:
                    picked_api["model"]  =  picked_api["model"][user_input_for_model - 1]

                    user_error = False
                else:
                    print(f"ERROR: You must pick between 1 and {index + 1}")

            except ValueError:
                print("ERROR: Something went wrong. Please try again\n")

    ###  API Key Set  ###
    if picked_api["api_key"] == "empty":
        load_dotenv()
        picked_api_provider = picked_api["provider"]
        env_api_key         = os.getenv(f"{picked_api_provider}_API_KEY")

        if env_api_key:
            picked_api["api_key"] = env_api_key
            print(f"{picked_api_provider} API key loaded from enviroment\n")
        else:
            user_input_api_key    = input(f"Please paste you {picked_api['provider']} API key\n")

            user_input_api_key    = str(user_input_api_key)
            picked_api["api_key"] = user_input_api_key

    return picked_api

#################################################
################## Page Fixer ###################
#################################################

def page_fixer(pdf, url, api_key, model, dpi):

    document, total_pdf_pages = pdf2doc(PDF = pdf)

    md_path   = f"{pdf.stem}.md"

    with open(md_path, "r", encoding = "utf-8") as md_file:
        md_content = md_file.read()

    pattern_for_unfinished = r"<!--\s*Page\s+(\d+)\s*-->"

    found_pages  = re.findall(pattern = pattern_for_unfinished, string = md_content)

    if found_pages:
        total_md_pages  = max([int(p) for p in found_pages])
    else:
        total_md_pages = 0

    if total_md_pages < total_pdf_pages:

        missing_pages = list(range(total_md_pages, total_pdf_pages))

        for page in missing_pages:
            full_page_content = api_connect(
                url        = url,
                api_key    = api_key,
                model      = model,
                document   = document,
                dpi        = dpi,
                page_count = total_pdf_pages,
                page       = page
            )
            save2md(document = full_page_content, filename = pdf)

        with open(md_path, "r", encoding = "utf-8") as md_file:
            md_content = md_file.read()
        print("Unfinished pages fixed")

    else:
        print("Markdown was fully converted\n")

    pattern_for_none = r"<!--\s*Page\s+(\d+)\s*-->\s*none\s*<!--\s*End of\s+\1\s*-->"
    pages_to_fix     = re.findall(pattern = pattern_for_none, string = md_content, flags = re.IGNORECASE)

    if pages_to_fix:
        pages_to_fix = [int(p) for p in pages_to_fix]
    else:
        pages_to_fix = []

    if pages_to_fix:
        for page in pages_to_fix:
            full_page_content = api_connect(
                url        = url,
                api_key    = api_key,
                model      = model,
                document   = document,
                dpi        = dpi,
                page_count = total_pdf_pages,
                page       = page - 1
            )

            specific_none_pattern = rf"<!--\s*Page\s+{page}\s*-->\s*none\s*<!--\s*End of\s+{page}\s*-->\s*"
            
            md_content = re.sub(specific_none_pattern, lambda _: full_page_content, md_content, flags = re.IGNORECASE)

            with open(md_path, "w", encoding = "utf-8") as md_file:
                md_file.write(md_content)
        print("Empty pages fixed")

    else:
        print("Markdown has no empty pages\n")

    document.close()

##################################################################################################
##################################################################################################

if __name__ == "__main__":

    start_over_again = "Yes"
    while (start_over_again == "Yes"):
        banner_block = text2art("PDF  2  MD ")
        print(banner_block)
        print("© 2026 Ioannis Stergiou | Licensed under MIT\n")

        # Scans for all pdf and md in the folder
        pdf_files_list = list(Path(".").glob("*.pdf"))
        md_files_list  = list(Path(".").glob("*.md"))

        md_files_stem  = [ ]
        for markdown in md_files_list:
            md_files_stem.append(markdown.stem)

        if not pdf_files_list:
            print("ERROR: No PDFs in this folder")
        else:
            user_error = True
            while user_error == True:

                print("Available PDFs in this Folder:")

                # Prints the name of every pdf in the current folder
                for index, pdf in enumerate(pdf_files_list):
                    if pdf.stem in md_files_stem:
                        print(f"[ {index + 1} ]* {pdf.name}")
                    else:
                        print(f"[ {index + 1} ] {pdf.name}")

                # User can choose whitch PDF wants to Convert.
                # 'n'  : For a specific PDF
                # '-1' : To convert every PDF in the folder
                # '-2' : To convert every PDF skipping every already converted PDF
                # '0'  : To Exit the Program
                raw_user_input = input("\nPick a pdf to convert into Markdown.\n-1: Convert All\n-2: Convert All (Skip already converted & Scan for Errors)\n0: Exit\n")

                # Check if User Intput for PDF pick was wrong
                try:
                    user_input = int(raw_user_input)

                    # User input must be between -1 and the number of total PDFs in the folder.
                    # If not, the loop will continue.
                    if (user_input < -2 or user_input > len(pdf_files_list)):
                        print(f"\n*** ERROR: You have to pick between 1 and {len(pdf_files_list)}.\n{user_input} is wrong! ***\n")
                        user_error = True
                    # If user input is valid, the loop will stop, and 'user_input' will used in the next check sequence.
                    else:
                        user_error = False
                # If user input is a string, this Error messege will appear, and the loop will continue.
                except ValueError:
                    print(f"\n*** ERROR ***\nIlligan Input: '{raw_user_input}'\nTry again.\n")
                    user_error = True

            if (user_input == 0):
                print("\nExiting")
            else:
                # We call the 'picked_api' function in witch user picks an API.
                # 'picked_api' contains information of the picked API, like 'url', 'api_key' and 'model'
                picked_api = api_picker()

                # Raw user input for DPI
                raw_user_input_dpi = input("Default DPI = 100\nYou can change this now. Accepted range: 100 to 1000.\n")
            
                # If user press Enter, DPI sets to 100
                if (raw_user_input_dpi.strip() == ""):
                    user_input_dpi = 100
                else:
                    # Checking for Errors in 'user_input_dpi'
                    user_error = True
                    while (user_error == True):
                        try:
                            user_input_dpi = int(raw_user_input_dpi)

                            # DPI must be between 100 to 1000.
                            if (user_input_dpi >= 100 and user_input_dpi <= 1000):
                                user_error = False
                            # If user input for DPI is illigal, the loop will continue, providing user a new messege, asking to try again.
                            else:
                                raw_user_input_dpi = input("ERROR: DPI was Wrong. Accepted range: 100 to 1000.\nTry Again\n")
                        except ValueError:
                            raw_user_input_dpi = input(f"'{raw_user_input_dpi}' is illigal. Accepted range: 100 to 1000\nTry Again.\n")


                print("#" * 100 + "\n")

                try:
                    # In case User wants to Convert every PDF into Markdown in the folder
                    if (user_input == -1):
    
                        for index, pdf in enumerate(pdf_files_list):
                            print(f"[ {index + 1} ] {pdf.name} is now converting using {picked_api['model']} . . .\n")
                            pdf2md(
                                url     = picked_api["url"],
                                api_key = picked_api["api_key"],
                                model   = picked_api["model"],
                                pdf     = pdf.name,
                                dpi     = user_input_dpi
                            )

                    elif (user_input == -2):
                        for index, pdf in enumerate(pdf_files_list):
                            if pdf.stem not in md_files_stem:
                                print(f"[ {index + 1} ] {pdf.name} is now converting using {picked_api['model']} . . .\n")
                                pdf2md(
                                    url     = picked_api["url"],
                                    api_key = picked_api["api_key"],
                                    model   = picked_api["model"],
                                    pdf     = pdf.name,
                                    dpi     = user_input_dpi
                                )
                            elif pdf.stem in md_files_stem:
                                print(f"[ {index + 1} ] {pdf.name}, is getting scanned for errors using {picked_api['model']} . . .\n")
                                page_fixer(
                                    pdf     = pdf,
                                    url     = picked_api["url"],
                                    api_key = picked_api["api_key"],
                                    model   = picked_api["model"],
                                    dpi     = user_input_dpi,
                                )

                    # In case User wants to Convers a specific PDF into Markdown in the folder
                    else:
                        print(f"[ {user_input} ] {pdf_files_list[user_input - 1].name} is now converting using {picked_api['model']} . . .\n")
                        pdf2md(
                            url     = picked_api["url"],
                            api_key = picked_api["api_key"],
                            model   = picked_api["model"],
                            pdf     = pdf_files_list[user_input - 1].name,
                            dpi     = user_input_dpi
                        )

                # If the Conversion unexpectedly stops, or any error occurred, the following information will be displayed.
                # Usually, the errors occurring during API calls.
                except Exception as e:
                    print("\n*** *** Fatal Error *** ***\nCheck the following parameters for errors:")
                    print(f"API Provider = {picked_api['provider']}")
                    print(f"API URL      = {picked_api['url']}")
                    print(f"API Key      = {picked_api['api_key']}")
                    print(f"Model        = {picked_api['model']}")
                    print(f"DPI          = {user_input_dpi}")
                    print(f"\nAPI call limit reached, or the Local Server is configured incorrectly.\n{e}")

        start_over_again = input("\nType 'Yes' if you wish to use PDF-2-Markdown Again\nPress 'ENTER' to end the task ...\n")