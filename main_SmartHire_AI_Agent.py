# Main file

"""
SmartHire AI Agent command-line application.
"""

import json
import re
from pathlib import Path

from Questions import questions
from InterviewAgent import MockInterviewAgent
from LLMengine import ask_llm
from Reportsgenerator import save_report


QUESTIONS_PER_TOPIC = 6
MAX_RESUME_CHARACTERS = 12000


def print_header():
    print("=" * 70)
    print("              AI Mock Interview Agent")
    print("              Text Based Version")
    print("              Author : Himani Ramesh Salunke")
    print("              Powered by Local Llama3 & Ollama")
    print("=" * 70)


def show_menu():
    print("\nSelect Interview Mode:")
    print("1. Start Full Interview")
    print("2. Resume-based Interview")
    print("3. Start Topic-wise Interview")
    print("4. Exit")


def get_available_topics():
    """Return unique topics in their question-bank order."""
    return list(dict.fromkeys(item["topic"] for item in questions))


def get_questions_for_topic(topic):
    """Return the fixed question set for a topic, requiring at least five."""
    selected_questions = [
        item for item in questions if item["topic"] == topic
    ]
    if len(selected_questions) < 5:
        raise ValueError(
            f"Topic {topic!r} has only {len(selected_questions)} questions; "
            "at least five are required."
        )
    return selected_questions[:QUESTIONS_PER_TOPIC]


def read_resume(resume_path):
    """Extract resume text from a TXT, Markdown, PDF, or DOCX file."""
    path = Path(resume_path).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"Resume file not found: {path}")

    extension = path.suffix.lower()
    if extension in (".txt", ".md"):
        resume_text = path.read_text(encoding="utf-8")
    elif extension == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as error:
            raise RuntimeError(
                "PDF resume support requires pypdf. Install project requirements "
                "with: python -m pip install -r requirements.txt"
            ) from error
        reader = PdfReader(str(path))
        resume_text = "\n".join(
            page.extract_text() or "" for page in reader.pages
        )
    elif extension == ".docx":
        try:
            from docx import Document
        except ImportError as error:
            raise RuntimeError(
                "DOCX resume support requires python-docx. Install project "
                "requirements with: python -m pip install -r requirements.txt"
            ) from error
        document = Document(str(path))
        resume_text = "\n".join(
            paragraph.text for paragraph in document.paragraphs
        )
    else:
        raise ValueError(
            "Unsupported resume format. Use a .txt, .md, .pdf, or .docx file."
        )

    resume_text = resume_text.strip()
    if not resume_text:
        raise ValueError(
            "No readable text was found in the resume. Check the file contents "
            "and, for PDFs, use a text-based (not scanned image) PDF."
        )

    if len(resume_text) > MAX_RESUME_CHARACTERS:
        print(
            f"Resume text is longer than {MAX_RESUME_CHARACTERS} characters; "
            "only the beginning will be used to recommend topics."
        )
        resume_text = resume_text[:MAX_RESUME_CHARACTERS]
    return resume_text


def choose_resume_file():
    """Open a native file picker for the supported resume formats."""
    try:
        import tkinter as tk
        from tkinter import filedialog
    except ImportError as error:
        raise RuntimeError(
            "The file picker is unavailable. Enter the full resume path "
            "instead, or install Python with Tcl/Tk support."
        ) from error

    root = None
    try:
        root = tk.Tk()
        root.withdraw()
        return filedialog.askopenfilename(
            parent=root,
            title="Select the student's resume",
            filetypes=(
                ("Supported resume files", "*.txt *.md *.pdf *.docx"),
                ("All files", "*.*"),
            ),
        )
    except tk.TclError as error:
        raise RuntimeError(
            "Could not open the file picker. Enter the full resume path instead."
        ) from error
    finally:
        if root is not None:
            root.destroy()


def parse_recommended_topics(response, available_topics):
    """Parse fixed-bank topic names from JSON or a labeled text response."""
    response = response.strip()
    if response.startswith("```"):
        lines = response.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        response = "\n".join(lines).strip()

    payload = None
    try:
        payload = json.loads(response)
    except json.JSONDecodeError:
        decoder = json.JSONDecoder()
        for index, character in enumerate(response):
            if character == "{":
                try:
                    payload, _ = decoder.raw_decode(response[index:])
                    break
                except json.JSONDecodeError:
                    continue

    topics_by_name = {topic.casefold(): topic for topic in available_topics}
    recommended_topics = []
    candidates = (
        payload.get("topics", [])
        if isinstance(payload, dict) and isinstance(payload.get("topics"), list)
        else []
    )
    for candidate in candidates:
        if isinstance(candidate, str):
            topic = topics_by_name.get(candidate.strip().casefold())
            if topic and topic not in recommended_topics:
                recommended_topics.append(topic)

    if not recommended_topics and re.search(
        r"\b(?:recommend(?:ed|ation)?s?|suggest(?:ed|ion)?s?|topics?)\b",
        response,
        re.IGNORECASE,
    ):
        mentions = []
        for topic in available_topics:
            match = re.search(
                rf"(?<!\w){re.escape(topic)}(?!\w)",
                response,
                re.IGNORECASE,
            )
            if match:
                mentions.append((match.start(), topic))
        recommended_topics = [
            topic for _, topic in sorted(mentions, key=lambda mention: mention[0])
        ]

    if not recommended_topics:
        candidates_from_text = re.split(
            r"[\n,;]|\s+and\s+|\s*&\s*",
            response,
            flags=re.IGNORECASE,
        )
        for candidate in candidates_from_text:
            candidate = re.sub(r"^\s*(?:\d+[.)]\s*|[-*]\s*)", "", candidate)
            candidate = candidate.strip(" \t\r\n.:[]\"'")
            topic = topics_by_name.get(candidate.casefold())
            if topic and topic not in recommended_topics:
                recommended_topics.append(topic)

    if not recommended_topics:
        raise ValueError(
            "Ollama's response did not contain recognizable question-bank "
            "topic recommendations. Please retry the resume analysis."
        )
    return recommended_topics[:5]


def recommend_topics(resume_text):
    """Ask the local LLM to recommend topics from the fixed question bank."""
    available_topics = get_available_topics()
    prompt = f"""
You are matching a student's resume to technical interview topics.
Recommend between 1 and 5 topics that are supported by the resume.
Choose topic names only from this exact list:
{json.dumps(available_topics)}

Return only a JSON object, without Markdown fences or explanation:
{{"topics": ["Python", "Machine Learning"]}}

Resume:
<resume>
{resume_text}
</resume>
"""
    response = ask_llm(prompt)
    return parse_recommended_topics(response, available_topics)


def start_interview(agent, selected_questions, allow_early_exit=True):
    """Conduct an interview using the supplied fixed question set."""
    for index, item in enumerate(selected_questions, start=1):
        topic = item["topic"]
        question = item["question"]

        print("\n" + "=" * 70)
        print(f"Question {index} of {len(selected_questions)}")
        print("Topic    :", topic)
        print("Question :", question)
        print("=" * 70)

        answer = input("\nEnter your answer:\n")
        if answer.strip() == "":
            answer = "Student did not provide any answer."

        print("\nEvaluating your answer using LLM...")
        evaluation = agent.evaluate_answer(topic, question, answer)
        print("\nEvaluation Result:")
        print("-" * 70)
        print(evaluation)
        print("-" * 70)

        if allow_early_exit and index < len(selected_questions):
            choice = input("\nDo you want to continue? yes/no: ")
            if choice.strip().lower() != "yes":
                break


def finish_interview(agent, student_name):
    report = agent.generate_final_report()
    print(report)
    filename = save_report(student_name, report)
    print("\nInterview completed successfully.")
    print("Final report generated successfully.")
    print("Report saved at:", filename)


def run_resume_interview(agent):
    print(
        "\nResume text is analyzed by the locally running Ollama model "
        "to recommend topics."
    )
    resume_path = input(
        "Enter the resume path, or press Enter to browse "
        "(.txt, .md, .pdf, or .docx): "
    ).strip().strip('"').strip("'")
    if not resume_path:
        resume_path = choose_resume_file()
        if not resume_path:
            print("\nNo resume selected. Resume-based interview canceled.")
            return False

    resume_text = read_resume(resume_path)

    print("\nAnalyzing resume and matching it to question-bank topics...")
    recommended_topics = recommend_topics(resume_text)
    print("\nRecommended topics:")
    for index, topic in enumerate(recommended_topics, start=1):
        print(f"{index}. {topic}")

    try:
        topic_choice = int(input("\nSelect a recommended topic number: "))
    except ValueError as error:
        raise ValueError("Enter a number from the recommended topic list.") from error
    if topic_choice < 1 or topic_choice > len(recommended_topics):
        raise ValueError("The selected topic number is outside the recommended list.")

    selected_topic = recommended_topics[topic_choice - 1]
    selected_questions = get_questions_for_topic(selected_topic)
    print(
        f"\nStarting {selected_topic} interview with "
        f"{len(selected_questions)} questions."
    )
    start_interview(agent, selected_questions, allow_early_exit=False)
    return True


def run_topic_interview(agent):
    topics = get_available_topics()
    print("\nAvailable Topics:")
    for index, topic in enumerate(topics, start=1):
        print(f"{index}. {topic}")

    try:
        topic_choice = int(input("\nSelect topic number: "))
    except ValueError as error:
        raise ValueError("Enter a number from the available topic list.") from error
    if topic_choice < 1 or topic_choice > len(topics):
        raise ValueError("The selected topic number is outside the available list.")

    selected_topic = topics[topic_choice - 1]
    selected_questions = get_questions_for_topic(selected_topic)
    print(
        f"\nYou selected {selected_topic}; "
        f"this interview has {len(selected_questions)} questions."
    )
    start_interview(agent, selected_questions)


def main():
    print_header()
    print("\nWelcome to Marvellous SmartHire AI Mock Interview Agent.")
    print("This system conducts technical interviews using text input and LLM evaluation.")
    print("The LLM runs locally through Ollama; resume text stays on this machine.\n")

    student_name = input("Enter student name: ").strip() or "Student"
    agent = MockInterviewAgent(student_name)

    print(f"\nWelcome {student_name} to Marvellous Infosystems AI Mock Interview.")

    while True:
        show_menu()
        choice = input("\nEnter your choice: ").strip()

        try:
            if choice == "1":
                start_interview(agent, questions)
                finish_interview(agent, student_name)
                break
            elif choice == "2":
                if not run_resume_interview(agent):
                    continue
                finish_interview(agent, student_name)
                break
            elif choice == "3":
                run_topic_interview(agent)
                finish_interview(agent, student_name)
                break
            elif choice == "4":
                print("\nThank you for using SmartHire AI Mock Interview Agent.")
                break
            else:
                print("\nInvalid choice. Please try again.")
        except (OSError, RuntimeError, ValueError) as error:
            print(f"\nCould not start the interview: {error}")


if __name__ == "__main__":
    main()
