"""
Idempotent seed script for local MongoDB.

Usage:
    uv run python scripts/seed_internships.py
    uv run python scripts/seed_internships.py --no-embed
    uv run python scripts/seed_internships.py --promote-admin you@example.com
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.config import settings
from app.database.connection import close_mongo, connect_mongo, get_db
from app.services.embeddings import embed_texts, get_embedding_model_name
from app.services.semantic_text import build_internship_semantic_fields


def _deadline(days_ahead: int) -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=days_ahead)


SEED_INTERNSHIPS: list[dict] = [
    {
        "title": "Backend Engineering Intern (Python/FastAPI)",
        "company": "FinStack Labs",
        "location": "Bengaluru",
        "work_mode": "hybrid",
        "domain": "Backend Development",
        "description": (
            "Build and maintain RESTful microservices using Python and FastAPI, "
            "design MongoDB and PostgreSQL schemas, write async tests, and collaborate "
            "with product engineers on payment APIs."
        ),
        "required_skills": ["Python", "FastAPI", "REST APIs", "SQL"],
        "preferred_skills": ["MongoDB", "Docker", "Git"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "BCA", "MCA"],
            "allowed_departments": ["CSE", "IT", "AI&DS", "AI&ML"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 7.0,
            "experience_levels": ["Fresher", "Beginner"],
        },
        "stipend": "INR 25,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/finstack-backend",
        "deadline": _deadline(45),
        "is_active": True,
    },
    {
        "title": "Python API Developer Intern",
        "company": "CloudCart Systems",
        "location": "Hyderabad",
        "work_mode": "remote",
        "domain": "Backend Development",
        "description": (
            "Work on order processing web APIs, authentication flows with JWT, "
            "database indexing, and background job queues for an e-commerce platform."
        ),
        "required_skills": ["Python", "REST APIs", "MongoDB"],
        "preferred_skills": ["FastAPI", "Redis", "Docker"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "B.Sc", "BCA", "MCA"],
            "allowed_departments": [],
            "graduation_years": [2026, 2027, 2028],
            "min_cgpa": 6.5,
            "experience_levels": [],
        },
        "stipend": "INR 18,000/month",
        "duration": "3 months",
        "apply_url": "https://example.com/jobs/cloudcart-python",
        "deadline": _deadline(30),
        "is_active": True,
    },
    {
        "title": "Node.js Backend Intern",
        "company": "PayLoop Technologies",
        "location": "Pune",
        "work_mode": "onsite",
        "domain": "Backend Development",
        "description": (
            "Develop scalable backend services in Node.js and Express, integrate "
            "webhook handlers, and optimize PostgreSQL queries for high-volume transactions."
        ),
        "required_skills": ["JavaScript", "Node.js", "SQL", "REST APIs"],
        "preferred_skills": ["TypeScript", "Docker", "Redis"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "MCA"],
            "allowed_departments": ["CSE", "IT"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 7.5,
            "experience_levels": ["Fresher"],
        },
        "stipend": "INR 22,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/payloop-node",
        "deadline": _deadline(40),
        "is_active": True,
    },
    {
        "title": "Java Spring Boot Intern",
        "company": "CoreBank Software",
        "location": "Chennai",
        "work_mode": "hybrid",
        "domain": "Backend Development",
        "description": (
            "Assist the core banking team in building enterprise APIs with Java and "
            "Spring Boot, writing JUnit tests, and documenting OpenAPI specifications."
        ),
        "required_skills": ["Java", "Spring Boot", "SQL"],
        "preferred_skills": ["Microservices", "Git", "Docker"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "M.Tech", "MCA"],
            "allowed_departments": ["CSE", "IT", "ECE"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 7.5,
            "experience_levels": [],
        },
        "stipend": "INR 20,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/corebank-java",
        "deadline": _deadline(50),
        "is_active": True,
    },
    {
        "title": "AI / NLP Engineering Intern",
        "company": "VerbaAI Research",
        "location": "Bengaluru",
        "work_mode": "hybrid",
        "domain": "AI/ML",
        "description": (
            "Build semantic search pipelines, text embedding workflows, and RAG "
            "evaluation benchmarks using Python, SentenceTransformers, and vector similarity."
        ),
        "required_skills": ["Python", "Machine Learning", "NLP"],
        "preferred_skills": ["PyTorch", "Transformers", "FastAPI", "NumPy"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "M.Tech", "M.Sc"],
            "allowed_departments": ["CSE", "IT", "AI&DS", "AI&ML", "DS"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 7.5,
            "experience_levels": [],
        },
        "stipend": "INR 30,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/verbaai-nlp",
        "deadline": _deadline(35),
        "is_active": True,
    },
    {
        "title": "Machine Learning Intern",
        "company": "PredictIQ Analytics",
        "location": "Hyderabad",
        "work_mode": "remote",
        "domain": "AI/ML",
        "description": (
            "Train and evaluate supervised learning models for churn prediction and "
            "demand forecasting using Scikit-learn, Pandas, and Jupyter notebooks."
        ),
        "required_skills": ["Python", "Machine Learning", "Pandas", "Scikit-learn"],
        "preferred_skills": ["SQL", "NumPy", "Matplotlib"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "B.Sc", "M.Sc", "MCA"],
            "allowed_departments": ["CSE", "IT", "AI&DS", "AI&ML", "DS", "ECE"],
            "graduation_years": [2026, 2027, 2028],
            "min_cgpa": 7.0,
            "experience_levels": [],
        },
        "stipend": "INR 20,000/month",
        "duration": "4 months",
        "apply_url": "https://example.com/jobs/predictiq-ml",
        "deadline": _deadline(42),
        "is_active": True,
    },
    {
        "title": "Computer Vision Intern",
        "company": "SightLine Robotics",
        "location": "Bengaluru",
        "work_mode": "onsite",
        "domain": "AI/ML",
        "description": (
            "Develop object detection and image segmentation pipelines for warehouse "
            "robots using PyTorch, OpenCV, and edge inference optimization."
        ),
        "required_skills": ["Python", "PyTorch", "OpenCV", "Deep Learning"],
        "preferred_skills": ["C++", "Linux", "CUDA"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "M.Tech"],
            "allowed_departments": ["CSE", "AI&ML", "AI&DS", "ECE"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 8.0,
            "experience_levels": [],
        },
        "stipend": "INR 35,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/sightline-cv",
        "deadline": _deadline(28),
        "is_active": True,
    },
    {
        "title": "Generative AI Application Intern",
        "company": "PromptForge Studio",
        "location": "Remote",
        "work_mode": "remote",
        "domain": "AI/ML",
        "description": (
            "Prototype LLM-powered assistants with grounded retrieval, prompt evaluation, "
            "structured JSON outputs, and FastAPI backend integration."
        ),
        "required_skills": ["Python", "NLP", "REST APIs"],
        "preferred_skills": ["FastAPI", "LangChain", "Vector Databases", "Prompt Engineering"],
        "eligibility": {
            "allowed_degrees": [],
            "allowed_departments": [],
            "graduation_years": [2026, 2027, 2028],
            "min_cgpa": None,
            "experience_levels": [],
        },
        "stipend": "INR 25,000/month",
        "duration": "3 months",
        "apply_url": "https://example.com/jobs/promptforge-genai",
        "deadline": _deadline(25),
        "is_active": True,
    },
    {
        "title": "Data Science Intern",
        "company": "MetricWave",
        "location": "Mumbai",
        "work_mode": "hybrid",
        "domain": "Data Science",
        "description": (
            "Analyze product telemetry, design A/B experiments, build statistical "
            "reports, and communicate actionable insights to growth teams."
        ),
        "required_skills": ["Python", "SQL", "Pandas", "Statistics"],
        "preferred_skills": ["Tableau", "Scikit-learn", "Excel"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "B.Sc", "M.Sc"],
            "allowed_departments": ["CSE", "IT", "AI&DS", "DS", "ECE"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 7.0,
            "experience_levels": [],
        },
        "stipend": "INR 22,000/month",
        "duration": "4 months",
        "apply_url": "https://example.com/jobs/metricwave-ds",
        "deadline": _deadline(38),
        "is_active": True,
    },
    {
        "title": "Data Analyst Intern",
        "company": "RetailPulse India",
        "location": "Gurugram",
        "work_mode": "hybrid",
        "domain": "Data Analytics",
        "description": (
            "Create KPI dashboards, write SQL aggregations over sales warehouses, "
            "and automate weekly reporting spreadsheets for store operations."
        ),
        "required_skills": ["SQL", "Excel", "Data Visualization"],
        "preferred_skills": ["Power BI", "Python", "Tableau"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "B.Sc", "BCA", "BBA", "MCA"],
            "allowed_departments": [],
            "graduation_years": [2026, 2027, 2028],
            "min_cgpa": 6.0,
            "experience_levels": [],
        },
        "stipend": "INR 15,000/month",
        "duration": "3 months",
        "apply_url": "https://example.com/jobs/retailpulse-da",
        "deadline": _deadline(55),
        "is_active": True,
    },
    {
        "title": "Data Engineering Intern",
        "company": "StreamGrid Data",
        "location": "Bengaluru",
        "work_mode": "hybrid",
        "domain": "Data Engineering",
        "description": (
            "Build ETL pipelines with Python and Apache Airflow, validate data quality "
            "checks, and model analytical tables in PostgreSQL and cloud storage."
        ),
        "required_skills": ["Python", "SQL", "ETL"],
        "preferred_skills": ["Airflow", "Spark", "Docker", "AWS"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "M.Tech", "MCA"],
            "allowed_departments": ["CSE", "IT", "AI&DS", "DS"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 7.0,
            "experience_levels": [],
        },
        "stipend": "INR 28,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/streamgrid-de",
        "deadline": _deadline(33),
        "is_active": True,
    },
    {
        "title": "Frontend React Intern",
        "company": "PixelCraft Apps",
        "location": "Bengaluru",
        "work_mode": "remote",
        "domain": "Frontend Development",
        "description": (
            "Build responsive, accessible web interfaces using React, TypeScript, "
            "and Tailwind CSS, consuming REST APIs and collaborating with UX designers."
        ),
        "required_skills": ["JavaScript", "React", "HTML", "CSS"],
        "preferred_skills": ["TypeScript", "Tailwind CSS", "Git"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "BCA", "B.Sc", "MCA"],
            "allowed_departments": [],
            "graduation_years": [2026, 2027, 2028],
            "min_cgpa": None,
            "experience_levels": [],
        },
        "stipend": "INR 16,000/month",
        "duration": "4 months",
        "apply_url": "https://example.com/jobs/pixelcraft-react",
        "deadline": _deadline(31),
        "is_active": True,
    },
    {
        "title": "Next.js Web Developer Intern",
        "company": "LaunchPad SaaS",
        "location": "Remote",
        "work_mode": "remote",
        "domain": "Frontend Development",
        "description": (
            "Develop marketing pages, interactive dashboards, and SEO-friendly "
            "server-rendered routes using Next.js, TypeScript, and modern CSS."
        ),
        "required_skills": ["TypeScript", "React", "Next.js", "CSS"],
        "preferred_skills": ["GraphQL", "Figma", "Testing Library"],
        "eligibility": {
            "allowed_degrees": [],
            "allowed_departments": [],
            "graduation_years": [2026, 2027, 2028],
            "min_cgpa": 6.5,
            "experience_levels": [],
        },
        "stipend": "INR 20,000/month",
        "duration": "3 months",
        "apply_url": "https://example.com/jobs/launchpad-nextjs",
        "deadline": _deadline(29),
        "is_active": True,
    },
    {
        "title": "Full Stack Developer Intern (MERN)",
        "company": "EduSphere Learning",
        "location": "Chennai",
        "work_mode": "hybrid",
        "domain": "Full Stack Development",
        "description": (
            "Ship student dashboard features across MongoDB, Express, React, and "
            "Node.js including authentication, course progress tracking, and search."
        ),
        "required_skills": ["JavaScript", "React", "Node.js", "MongoDB"],
        "preferred_skills": ["Express", "TypeScript", "Git"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "BCA", "MCA", "B.Sc"],
            "allowed_departments": ["CSE", "IT", "AI&DS", "ECE"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 6.5,
            "experience_levels": [],
        },
        "stipend": "INR 18,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/edusphere-mern",
        "deadline": _deadline(44),
        "is_active": True,
    },
    {
        "title": "Full Stack Intern (Python + React)",
        "company": "HealthBridge Tech",
        "location": "Kochi",
        "work_mode": "hybrid",
        "domain": "Full Stack Development",
        "description": (
            "Build appointment booking and clinical intake workflows using FastAPI "
            "on the backend, React on the frontend, and MongoDB for document storage."
        ),
        "required_skills": ["Python", "React", "REST APIs"],
        "preferred_skills": ["FastAPI", "MongoDB", "Docker"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "BCA", "MCA"],
            "allowed_departments": ["CSE", "IT", "AI&DS", "AI&ML"],
            "graduation_years": [2026, 2027, 2028],
            "min_cgpa": 7.0,
            "experience_levels": [],
        },
        "stipend": "INR 20,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/healthbridge-fs",
        "deadline": _deadline(41),
        "is_active": True,
    },
    {
        "title": "Cloud & DevOps Intern",
        "company": "InfraPilot Cloud",
        "location": "Bengaluru",
        "work_mode": "remote",
        "domain": "Cloud & DevOps",
        "description": (
            "Automate CI/CD pipelines with GitHub Actions, containerize microservices "
            "using Docker, monitor logs, and assist with AWS infrastructure templates."
        ),
        "required_skills": ["Linux", "Docker", "Git", "CI/CD"],
        "preferred_skills": ["AWS", "Kubernetes", "Terraform", "Python"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "MCA"],
            "allowed_departments": ["CSE", "IT", "ECE"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 7.0,
            "experience_levels": [],
        },
        "stipend": "INR 24,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/infrapilot-devops",
        "deadline": _deadline(37),
        "is_active": True,
    },
    {
        "title": "Site Reliability Engineering Intern",
        "company": "ScaleMesh Networks",
        "location": "Hyderabad",
        "work_mode": "hybrid",
        "domain": "Cloud & DevOps",
        "description": (
            "Improve service observability using Prometheus and Grafana, automate "
            "health checks in Python or Bash, and troubleshoot containerized workloads."
        ),
        "required_skills": ["Linux", "Python", "Docker"],
        "preferred_skills": ["Kubernetes", "Prometheus", "Bash", "AWS"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "M.Tech"],
            "allowed_departments": ["CSE", "IT", "ECE", "EEE"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 7.5,
            "experience_levels": [],
        },
        "stipend": "INR 26,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/scalemesh-sre",
        "deadline": _deadline(48),
        "is_active": True,
    },
    {
        "title": "Cybersecurity Analyst Intern",
        "company": "ShieldVault Sec",
        "location": "Noida",
        "work_mode": "onsite",
        "domain": "Cybersecurity",
        "description": (
            "Support vulnerability assessments, OWASP web application testing, "
            "log triage, and security hardening reviews for cloud-hosted apps."
        ),
        "required_skills": ["Networking", "Linux", "Web Security"],
        "preferred_skills": ["Python", "OWASP", "SIEM", "Burp Suite"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "MCA", "M.Sc"],
            "allowed_departments": ["CSE", "IT", "Cybersecurity", "ECE"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 6.8,
            "experience_levels": [],
        },
        "stipend": "INR 19,000/month",
        "duration": "4 months",
        "apply_url": "https://example.com/jobs/shieldvault-sec",
        "deadline": _deadline(36),
        "is_active": True,
    },
    {
        "title": "Android Developer Intern (Kotlin)",
        "company": "PocketPay Mobile",
        "location": "Bengaluru",
        "work_mode": "hybrid",
        "domain": "Mobile Development",
        "description": (
            "Build native Android screens using Kotlin and Jetpack Compose, "
            "integrate REST APIs, and improve app startup performance."
        ),
        "required_skills": ["Kotlin", "Android", "REST APIs"],
        "preferred_skills": ["Jetpack Compose", "Git", "Firebase"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "BCA", "MCA"],
            "allowed_departments": ["CSE", "IT", "ECE"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 6.5,
            "experience_levels": [],
        },
        "stipend": "INR 20,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/pocketpay-android",
        "deadline": _deadline(43),
        "is_active": True,
    },
    {
        "title": "Flutter Mobile App Intern",
        "company": "QuickServe Apps",
        "location": "Coimbatore",
        "work_mode": "remote",
        "domain": "Mobile Development",
        "description": (
            "Create cross-platform iOS and Android delivery tracking apps with "
            "Flutter and Dart, managing state cleanly and integrating push notifications."
        ),
        "required_skills": ["Flutter", "Dart", "Git"],
        "preferred_skills": ["Firebase", "REST APIs", "UI Design"],
        "eligibility": {
            "allowed_degrees": [],
            "allowed_departments": [],
            "graduation_years": [2026, 2027, 2028],
            "min_cgpa": None,
            "experience_levels": [],
        },
        "stipend": "INR 14,000/month",
        "duration": "3 months",
        "apply_url": "https://example.com/jobs/quickserve-flutter",
        "deadline": _deadline(27),
        "is_active": True,
    },
    {
        "title": "QA Automation Engineering Intern",
        "company": "BugZero Systems",
        "location": "Pune",
        "work_mode": "hybrid",
        "domain": "Quality Assurance",
        "description": (
            "Write automated end-to-end tests with Playwright and pytest, report "
            "reproducible defects, and verify API regression suites on every release."
        ),
        "required_skills": ["Testing", "Python", "SQL"],
        "preferred_skills": ["Pytest", "Playwright", "Selenium", "Postman"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "BCA", "B.Sc", "MCA"],
            "allowed_departments": ["CSE", "IT", "ECE", "EEE"],
            "graduation_years": [2025, 2026, 2027],
            "min_cgpa": 6.0,
            "experience_levels": [],
        },
        "stipend": "INR 15,000/month",
        "duration": "4 months",
        "apply_url": "https://example.com/jobs/bugzero-qa",
        "deadline": _deadline(39),
        "is_active": True,
    },
    {
        "title": "UI/UX Design Intern",
        "company": "StudioOrbit",
        "location": "Remote",
        "work_mode": "remote",
        "domain": "UI/UX Design",
        "description": (
            "Design wireframes, interactive Figma prototypes, and design system "
            "components for student-facing web and mobile products."
        ),
        "required_skills": ["Figma", "Wireframing", "UI Design"],
        "preferred_skills": ["Prototyping", "User Research", "HTML", "CSS"],
        "eligibility": {
            "allowed_degrees": [],
            "allowed_departments": [],
            "graduation_years": [2026, 2027, 2028],
            "min_cgpa": None,
            "experience_levels": [],
        },
        "stipend": "INR 14,000/month",
        "duration": "3 months",
        "apply_url": "https://example.com/jobs/studioorbit-ux",
        "deadline": _deadline(34),
        "is_active": True,
    },
    {
        "title": "Embedded Systems & IoT Intern",
        "company": "GridSense Hardware",
        "location": "Chennai",
        "work_mode": "onsite",
        "domain": "Embedded & IoT",
        "description": (
            "Write firmware in C/C++ for ESP32 and STM32 sensor nodes, stream "
            "telemetry over MQTT, and validate hardware prototypes in the lab."
        ),
        "required_skills": ["C", "C++", "Microcontrollers"],
        "preferred_skills": ["ESP32", "MQTT", "Python", "Linux"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "M.Tech"],
            "allowed_departments": ["ECE", "EEE", "CSE", "Mechatronics"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 7.0,
            "experience_levels": [],
        },
        "stipend": "INR 18,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/gridsense-iot",
        "deadline": _deadline(47),
        "is_active": True,
    },
    {
        "title": "Software Engineering Intern (2026 Batch Only)",
        "company": "ApexCore Enterprise",
        "location": "Bengaluru",
        "work_mode": "onsite",
        "domain": "Software Engineering",
        "description": (
            "Join a high-bar platform team working on distributed systems, API "
            "reliability, data structures, and production debugging."
        ),
        "required_skills": ["Data Structures", "Algorithms", "Python", "SQL"],
        "preferred_skills": ["Java", "C++", "Docker", "System Design"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E"],
            "allowed_departments": ["CSE", "IT"],
            "graduation_years": [2026],
            "min_cgpa": 8.5,
            "experience_levels": ["Fresher"],
        },
        "stipend": "INR 45,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/apexcore-swe",
        "deadline": _deadline(20),
        "is_active": True,
    },
    {
        "title": "Product Management Intern",
        "company": "FlowDesk SaaS",
        "location": "Mumbai",
        "work_mode": "hybrid",
        "domain": "Product Management",
        "description": (
            "Conduct user interviews, write concise product specs, prioritize "
            "feature backlogs, and track launch adoption metrics with engineering."
        ),
        "required_skills": ["Communication", "Analytics", "User Research"],
        "preferred_skills": ["SQL", "Figma", "Notion", "Excel"],
        "eligibility": {
            "allowed_degrees": [],
            "allowed_departments": [],
            "graduation_years": [2026, 2027],
            "min_cgpa": 6.5,
            "experience_levels": [],
        },
        "stipend": "INR 20,000/month",
        "duration": "3 months",
        "apply_url": "https://example.com/jobs/flowdesk-pm",
        "deadline": _deadline(46),
        "is_active": True,
    },
    {
        "title": "Database Administration Intern",
        "company": "VaultDB Services",
        "location": "Hyderabad",
        "work_mode": "onsite",
        "domain": "Backend Development",
        "description": (
            "Assist with backup automation, MongoDB and PostgreSQL index tuning, "
            "query plan inspection, and role-based access configuration."
        ),
        "required_skills": ["SQL", "MongoDB", "Linux"],
        "preferred_skills": ["PostgreSQL", "Python", "Shell Scripting"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "BCA", "MCA"],
            "allowed_departments": ["CSE", "IT"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 6.8,
            "experience_levels": [],
        },
        "stipend": "INR 17,000/month",
        "duration": "4 months",
        "apply_url": "https://example.com/jobs/vaultdb-dba",
        "deadline": _deadline(32),
        "is_active": True,
    },
    {
        "title": "Research Intern - Recommender Systems",
        "company": "RecSys Lab India",
        "location": "Bengaluru",
        "work_mode": "hybrid",
        "domain": "AI/ML",
        "description": (
            "Experiment with content-based and hybrid recommendation engines, "
            "offline ranking metrics like Recall@K and MRR, and vector retrieval."
        ),
        "required_skills": ["Python", "Machine Learning", "NumPy"],
        "preferred_skills": ["PyTorch", "NLP", "Pandas", "Information Retrieval"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "M.Tech", "M.Sc"],
            "allowed_departments": ["CSE", "IT", "AI&DS", "AI&ML", "DS"],
            "graduation_years": [2026, 2027, 2028],
            "min_cgpa": 7.5,
            "experience_levels": [],
        },
        "stipend": "INR 30,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/recsys-lab",
        "deadline": _deadline(40),
        "is_active": True,
    },
    {
        "title": "Technical Content & Developer Relations Intern",
        "company": "DevDocs HQ",
        "location": "Remote",
        "work_mode": "remote",
        "domain": "Developer Relations",
        "description": (
            "Write clear API tutorials, build small Python and JavaScript sample "
            "apps, and improve onboarding guides for developer SDKs."
        ),
        "required_skills": ["Technical Writing", "Git", "REST APIs"],
        "preferred_skills": ["Python", "JavaScript", "Markdown", "FastAPI"],
        "eligibility": {
            "allowed_degrees": [],
            "allowed_departments": [],
            "graduation_years": [2026, 2027, 2028],
            "min_cgpa": None,
            "experience_levels": [],
        },
        "stipend": "INR 16,000/month",
        "duration": "3 months",
        "apply_url": "https://example.com/jobs/devdocs-devrel",
        "deadline": _deadline(52),
        "is_active": True,
    },
    {
        "title": "Go Microservices Intern",
        "company": "FastRoute Logistics",
        "location": "Gurugram",
        "work_mode": "hybrid",
        "domain": "Backend Development",
        "description": (
            "Build high-throughput tracking services in Go, design gRPC and REST "
            "contracts, and containerize services for staging deployments."
        ),
        "required_skills": ["Go", "REST APIs", "SQL"],
        "preferred_skills": ["Docker", "gRPC", "Kubernetes", "Redis"],
        "eligibility": {
            "allowed_degrees": ["B.Tech", "B.E", "MCA"],
            "allowed_departments": ["CSE", "IT"],
            "graduation_years": [2026, 2027],
            "min_cgpa": 7.2,
            "experience_levels": [],
        },
        "stipend": "INR 25,000/month",
        "duration": "6 months",
        "apply_url": "https://example.com/jobs/fastroute-go",
        "deadline": _deadline(35),
        "is_active": True,
    },
    {
        "title": "Blockchain / Web3 Backend Intern",
        "company": "ChainLedger Labs",
        "location": "Remote",
        "work_mode": "remote",
        "domain": "Backend Development",
        "description": (
            "Index smart contract events, expose Node.js and Python APIs for wallet "
            "analytics, and write unit tests for transaction verification pipelines."
        ),
        "required_skills": ["JavaScript", "REST APIs", "Git"],
        "preferred_skills": ["Solidity", "Node.js", "Python", "PostgreSQL"],
        "eligibility": {
            "allowed_degrees": [],
            "allowed_departments": [],
            "graduation_years": [2026, 2027, 2028],
            "min_cgpa": None,
            "experience_levels": [],
        },
        "stipend": "INR 22,000/month",
        "duration": "4 months",
        "apply_url": "https://example.com/jobs/chainledger-web3",
        "deadline": _deadline(49),
        "is_active": True,
    },
]


async def seed(run_embed: bool, promote_admin: str | None) -> None:
    await connect_mongo()
    db = get_db()
    try:
        if promote_admin:
            email = promote_admin.strip().lower()
            res = await db.users.update_one({"email": email}, {"$set": {"role": "admin"}})
            if res.matched_count == 0:
                print(f"No user found with email '{email}'. Register first, then retry.")
            else:
                print(f"Promoted '{email}' to admin.")

        now = datetime.now(timezone.utc)
        inserted = 0
        updated = 0
        model_name = get_embedding_model_name()

        to_embed_ids: list[str] = []
        to_embed_texts: list[str] = []

        for raw in SEED_INTERNSHIPS:
            sem_text, sem_hash = build_internship_semantic_fields(raw)
            existing = await db.internships.find_one(
                {"company": raw["company"], "title": raw["title"]}
            )

            if existing is None:
                doc_id = str(uuid4())
                doc = {
                    "_id": doc_id,
                    **raw,
                    "semantic_text": sem_text,
                    "semantic_hash": sem_hash,
                    "embedding": None,
                    "embedding_model": None,
                    "created_at": now,
                    "updated_at": now,
                }
                await db.internships.insert_one(doc)
                inserted += 1
                if run_embed:
                    to_embed_ids.append(doc_id)
                    to_embed_texts.append(sem_text)
            else:
                doc_id = existing["_id"]
                await db.internships.update_one(
                    {"_id": doc_id},
                    {
                        "$set": {
                            **raw,
                            "semantic_text": sem_text,
                            "semantic_hash": sem_hash,
                            "updated_at": now,
                        }
                    },
                )
                updated += 1
                has_vec = (
                    isinstance(existing.get("embedding"), list)
                    and len(existing["embedding"]) > 0
                )
                needs_embed = (
                    not has_vec
                    or existing.get("semantic_hash") != sem_hash
                    or existing.get("embedding_model") != model_name
                )
                if run_embed and needs_embed:
                    to_embed_ids.append(doc_id)
                    to_embed_texts.append(sem_text)

        embedded_count = 0
        if run_embed and to_embed_texts:
            print(
                f"Generating embeddings for {len(to_embed_texts)} internship(s) "
                f"using '{settings.EMBEDDING_MODEL}'..."
            )
            vectors = embed_texts(to_embed_texts)
            for doc_id, vec in zip(to_embed_ids, vectors):
                await db.internships.update_one(
                    {"_id": doc_id},
                    {
                        "$set": {
                            "embedding": vec,
                            "embedding_model": model_name,
                            "updated_at": datetime.now(timezone.utc),
                        }
                    },
                )
                embedded_count += 1

        print(
            f"Seed complete: inserted={inserted}, updated={updated}, "
            f"embedded={embedded_count}, skipped_unchanged={len(SEED_INTERNSHIPS) - embedded_count if run_embed else 0}"
        )
    finally:
        await close_mongo()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed internships into local MongoDB.")
    parser.add_argument(
        "--no-embed",
        action="store_true",
        help="Insert/update internships without generating embeddings.",
    )
    parser.add_argument(
        "--promote-admin",
        type=str,
        default=None,
        help="Promote an existing registered user email to role=admin.",
    )
    args = parser.parse_args()
    asyncio.run(seed(run_embed=not args.no_embed, promote_admin=args.promote_admin))


if __name__ == "__main__":
    main()
