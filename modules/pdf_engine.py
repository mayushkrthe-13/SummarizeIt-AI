import time
from google import genai
import PyPDF2

MODELS = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.7-flash",
    "gemma-4-31b-it",
    "gemma-4-12b-it",
]

RETRYABLE_ERROR_CODES = ("503", "429", "UNAVAILABLE", "RESOURCE_EXHAUSTED")
RETRY_DELAY_SECONDS = 1.5


def extract_text_from_pdf(pdf_file):
    reader = PyPDF2.PdfReader(pdf_file)
    extracted_text = ""
    for page in reader.pages:
        text = page.extract_text()
        if text:
            extracted_text += text + "\n"
    return extracted_text, len(reader.pages)


def build_prompt(text: str, style: str, length: str) -> str:
    trimmed_text = text[:20000]

    if length == "Short":
        length_note = "Keep the summary brief and concise (around 5-7 bullet points or 1 short paragraph)."
    elif length == "Detailed":
        length_note = "Provide a thorough, detailed summary covering all major sections, supporting points, and important facts."
    else:
        length_note = "Keep the summary balanced and moderately detailed."

    if style == "Short Paragraph":
        instruction = f"Write a clear, concise paragraph summary of the main ideas. {length_note}"
    elif style == "Key Takeaways & Study Notes":
        instruction = (
            f"Organize the summary into:\n"
            f"1. Core Topic / Overview\n"
            f"2. Key Takeaways (bullet points)\n"
            f"3. Important Terms / Facts to Remember\n"
            f"{length_note}"
        )
    else:
        instruction = (
            f"Summarize the following text clearly using bullet points. "
            f"Highlight the main ideas, key takeaways, and important facts. {length_note}"
        )

    return f"""{instruction}

Text content:
{trimmed_text}
"""


def summarize_text(text: str, api_key: str, style: str = "Bullet Points", length: str = "Medium"):
    client = genai.Client(api_key=api_key)
    prompt = build_prompt(text, style, length)
    last_error = None

    for idx, model_name in enumerate(MODELS):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            if response.text:
                return response.text, model_name
        except Exception as e:
            last_error = e
            error_str = str(e)
            if any(code in error_str for code in RETRYABLE_ERROR_CODES):
                if idx < len(MODELS) - 1:
                    time.sleep(RETRY_DELAY_SECONDS)
                continue
            raise e

    raise RuntimeError(f"All fallback models failed. Last error: {last_error}")


def answer_question_from_pdf(text: str, question: str, api_key: str):
    client = genai.Client(api_key=api_key)
    trimmed_text = text[:20000]
    qa_prompt = f"""Answer the user's question accurately using the PDF content below.
If the answer is not directly in the text, clearly mention what is available in the document.

Question:
{question}

PDF Text content:
{trimmed_text}
"""
    last_error = None
    for idx, model_name in enumerate(MODELS):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=qa_prompt,
            )
            if response.text:
                return response.text, model_name
        except Exception as e:
            last_error = e
            error_str = str(e)
            if any(code in error_str for code in RETRYABLE_ERROR_CODES):
                if idx < len(MODELS) - 1:
                    time.sleep(RETRY_DELAY_SECONDS)
                continue
            raise e

    raise RuntimeError(f"All fallback models failed. Last error: {last_error}")