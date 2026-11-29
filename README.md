# SmartHire AI Mock Interview Agent

A command-line mock interview application that asks technical questions, evaluates
answers with a locally running Llama 3 model through Ollama, and generates a
text interview report.

## Features

- Full interview using the fixed question bank.
- Topic-wise interview with six questions from the selected topic.
- Resume-based topic recommendations, followed by six questions for the
  selected recommended topic.
- Native file picker for selecting a resume, with manual path entry as an
  alternative.
- LLM-generated answer evaluations, scores, improvement suggestions, and
  question-by-question feedback.
- Timestamped reports saved under `reports/`.
- Resume formats: `.txt`, `.md`, `.pdf`, and `.docx`.

The question bank includes Python, OOP, Machine Learning, Deep Learning,
Transformer, LLM, RAG, and AI Agent topics, with six questions per topic.

## Requirements

- Python
- [Ollama](https://ollama.com/) with the `llama3` model
- Python packages listed in `requirements.txt`

## Setup

Install the Python dependencies:

```powershell
python -m pip install -r requirements.txt
```

Download the model:

```powershell
ollama pull llama3
```

Make sure Ollama is running, then launch the app from the repository directory:

```powershell
python main_SmartHire_AI_Agent.py
```

## Interview modes

1. **Full Interview** — uses the complete fixed question bank. After each
   evaluated answer, choose whether to continue.
2. **Resume-based Interview** — enter a path to a resume. The app extracts its
   text and asks the local Ollama model to recommend matching topics from the
   question bank. Choose one recommendation to start a six-question interview.
   The resume-based interview asks all six questions without an early-stop
   prompt.
3. **Topic-wise Interview** — choose any available question-bank topic for a
   six-question interview. You can stop early after an evaluated answer.
4. **Exit** — close the application.

For resume-based interviews, enter the resume's file path when prompted, or
press Enter to open a file picker. PDF resumes must contain extractable text;
scanned image-only PDFs are not supported. If a resume exceeds 12,000
characters, only its beginning is used for topic recommendations.

## Project files

- `main_SmartHire_AI_Agent.py` — command-line menu, interview flow, and resume
  text extraction.
- `Questions.py` — fixed question bank and topic list.
- `InterviewAgent.py` — answer evaluation, score extraction, interview history,
  and report content.
- `LLMengine.py` — requests and handles responses from the local Ollama API.
- `Reportsgenerator.py` — saves reports under `reports/`.
- `requirements.txt` — Python dependencies.

## Troubleshooting

- **Ollama connection error:** start Ollama and verify the `llama3` model is
  available with `ollama list`.
- **Missing Python package:** rerun `python -m pip install -r requirements.txt`.
- **Resume could not be read:** check the path and file extension. For PDFs,
  confirm the document contains selectable text rather than scanned images.
