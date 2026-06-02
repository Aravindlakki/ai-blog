# SaaS AI Blog & Content Studio Platform 🚀

An advanced, production-ready portfolio project demonstrating full-stack AI engineering, database integration, security systems, containerized deployment, and structured LLM usage with Google Gemini.

This application is designed using strict **Object-Oriented Programming (OOP)** patterns, **SQLAlchemy ORM** database mappings, **Bcrypt password security**, dynamic markdown parsers for **PDF/Word exports**, and visual data analysis.

---

## 🏗️ System Architecture

```mermaid
graph TD
    Client[Browser: Streamlit UI] --> Auth[src/auth.py: Bcrypt Auth]
    Client --> Gen[src/ai.py: Gemini AI Client]
    Client --> Analytics[src/analytics.py: Pandas Metrics]
    Client --> Exp[src/exporter.py: PDF / DOCX Generators]
    
    Auth --> DB[(SQLite / PostgreSQL ORM)]
    Gen --> DB
    Analytics --> DB
```

---

## ✨ Features Checklist

- [x] **User Authentication**: Secure Signin and Signup pages backed by bcrypt salt-and-hash algorithms and Streamlit state controllers.
- [x] **SQL Database Integration**: SQLite/PostgreSQL support utilizing SQLAlchemy ORM schema. Stores user profiles, generated copy, draft histories, and analytics.
- [x] **Structured AI Generation**: Interfaces with `google-genai` and Gemini 2.5 Flash to generate a complete markdown blog, meta description, estimated SEO score, FAQ list, and social copy (Twitter, LinkedIn) in a single request.
- [x] **Rich Text & Code Exporters**: Dynamic conversion of articles from markdown formatting into standard PDF (using `fpdf2`) and Word DOCX (using `python-docx`).
- [x] **Interactive Analytics Dashboard**: Visualization grids rendering category proportions and generation trends over time.
- [x] **On-Demand Quality Audit**: Mathematical evaluation of Flesch Reading Ease readability scores alongside grammar audit heuristics.
- [x] **Resume-Grade Architecture**: Fully modular package design, validation of configuration variables, automated logger pipelines outputting to `app.log`, and error controllers.

---

## 🛠️ Tech Stack & Key Libraries

- **Frontend**: [Streamlit](https://streamlit.io/) (interactive dashboard layout and states)
- **AI Core**: [Google Gemini 2.5](https://github.com/google/generative-ai-python) (`google-genai` SDK)
- **Database**: SQLite (default) / PostgreSQL support via [SQLAlchemy ORM](https://www.sqlalchemy.org/)
- **Security**: [Bcrypt](https://pypi.org/project/bcrypt/) (passwords hashing)
- **Exporters**: [python-docx](https://python-docx.readthedocs.io/) & [fpdf2](https://py-pdf.github.io/fpdf2/)
- **Data Engineering**: [Pandas](https://pandas.pydata.org/)
- **Testing**: [Unittest](https://docs.python.org/3/library/unittest.html) (Mocked AI queries and auth processes)
- **CI/CD**: GitHub Actions

---

## 🚀 Setup & Execution

### 1. Environment Configuration
Create a `.env` file in the root directory:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
DATABASE_URL=sqlite:///ai_blog.db
LOG_LEVEL=INFO
```

### 2. Local Installation
Verify you have Python 3.10+ installed, then run:
```bash
# 1. Create a virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows use: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Initialize application
streamlit run app.py
```

### 3. Docker Containerization
Ensure Docker is installed on your computer, then execute:
```bash
# Build and run containers
docker-compose up --build -d

# Verify logs
docker logs -f ai_blog_studio
```
The application will launch on `http://localhost:8501`.

---

## 🧪 Testing and CI/CD Quality

To execute the test suite locally:
```bash
python -m unittest discover -s tests
```
The GitHub Actions workflow configuration in `.github/workflows/ci.yml` validates code styling (`black`), checks for syntax issues (`flake8`), and executes the test harness automatically on every push or pull request to `main`.

---

## 🌐 Streamlit Cloud Deployment Guide

To deploy this application directly to the web using Streamlit Cloud:

1. Push this codebase to a public/private GitHub repository.
2. Visit [Streamlit Community Cloud](https://share.streamlit.io/) and log in with your GitHub account.
3. Click **New app**, select your repository, branch (`main`), and set the main file path to `app.py`.
4. Open the **Advanced settings** panel:
   - In **Secrets**, input your credentials:
     ```toml
     GOOGLE_API_KEY = "your_actual_gemini_api_key"
     DATABASE_URL = "sqlite:///ai_blog.db"
     LOG_LEVEL = "INFO"
     ```
5. Click **Deploy!** Streamlit Cloud will install dependencies from `requirements.txt` and launch the app.
