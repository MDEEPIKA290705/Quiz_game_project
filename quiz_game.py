import json
import os
import random
import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

try:
    import mysql.connector
except ImportError:  # pragma: no cover - dependency may be unavailable
    mysql = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
QUESTIONS_FILE = os.path.join(BASE_DIR, "questions.json")
DB_PATH = os.path.join(BASE_DIR, "quiz_app.db")


class QuizApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Quiz Master")
        self.root.geometry("980x700")
        self.root.configure(bg="#f2f5ff")
        self.root.minsize(920, 650)

        self.current_user = None
        self.db_backend = "sqlite"
        self.current_questions = []
        self.current_question_index = 0
        self.score = 0
        self.time_left = 0
        self.after_id = None
        self.current_question_data = None
        self.category_filter = tk.StringVar(value="All")
        self.difficulty_filter = tk.StringVar(value="Any")
        self.status_message = tk.StringVar(value="")

        self.init_database()
        self.build_ui()
        self.show_login()

    def init_database(self):
        self.db_backend = self._detect_database_backend()
        self._create_schema()
        self._seed_questions()
        self._ensure_admin_user()

    def _detect_database_backend(self):
        if mysql is None:
            return "sqlite"

        try:
            connection = mysql.connector.connect(
                host="localhost",
                user="root",
                password="",
                connect_timeout=3,
            )
            connection.close()
            return "mysql"
        except Exception:
            return "sqlite"

    def _create_schema(self):
        if self.db_backend == "mysql":
            self._execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(100) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    role VARCHAR(50) DEFAULT 'player',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            self._execute(
                """
                CREATE TABLE IF NOT EXISTS questions (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    category VARCHAR(100) NOT NULL,
                    difficulty VARCHAR(50) NOT NULL,
                    question TEXT NOT NULL,
                    options TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    created_by VARCHAR(100) DEFAULT 'admin',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            self._execute(
                """
                CREATE TABLE IF NOT EXISTS quiz_results (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(100) NOT NULL,
                    category VARCHAR(100) NOT NULL,
                    difficulty VARCHAR(50) NOT NULL,
                    score INT NOT NULL,
                    total_questions INT NOT NULL,
                    percentage DECIMAL(5,2) NOT NULL,
                    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    finished_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
        else:
            self._execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    role TEXT DEFAULT 'player',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            self._execute(
                """
                CREATE TABLE IF NOT EXISTS questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    question TEXT NOT NULL,
                    options TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    created_by TEXT DEFAULT 'admin',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            self._execute(
                """
                CREATE TABLE IF NOT EXISTS quiz_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    category TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    total_questions INTEGER NOT NULL,
                    percentage REAL NOT NULL,
                    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    finished_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def _seed_questions(self):
        count = self._fetch_one("SELECT COUNT(*) AS count FROM questions")
        if count and count["count"] > 0:
            return

        with open(QUESTIONS_FILE, "r", encoding="utf-8") as handle:
            data = json.load(handle)

        for item in data:
            options = json.dumps(item.get("options", []))
            self._execute(
                "INSERT INTO questions (category, difficulty, question, options, answer, created_by) VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    item.get("category", "GK"),
                    item.get("difficulty", "Medium"),
                    item.get("question", ""),
                    options,
                    item.get("answer", ""),
                    "admin",
                ),
            ) if self.db_backend == "mysql" else self._execute(
                "INSERT INTO questions (category, difficulty, question, options, answer, created_by) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    item.get("category", "GK"),
                    item.get("difficulty", "Medium"),
                    item.get("question", ""),
                    options,
                    item.get("answer", ""),
                    "admin",
                ),
            )

    def _ensure_admin_user(self):
        row = self._fetch_one("SELECT username FROM users WHERE username = 'admin'")
        if row is None:
            self._execute(
                "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
                ("admin", "admin123", "admin"),
            ) if self.db_backend == "mysql" else self._execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                ("admin", "admin123", "admin"),
            )

    def build_ui(self):
        self.header = tk.Label(
            self.root,
            text="Quiz Master",
            font=("Segoe UI", 22, "bold"),
            bg="#f2f5ff",
            fg="#214d7a",
        )
        self.header.pack(pady=(18, 8))

        self.status_label = tk.Label(
            self.root,
            textvariable=self.status_message,
            font=("Segoe UI", 10),
            bg="#f2f5ff",
            fg="#255a3d",
        )
        self.status_label.pack()

        self.content = tk.Frame(self.root, bg="#f2f5ff")
        self.content.pack(fill="both", expand=True, padx=24, pady=16)

    def clear_content(self):
        for widget in self.content.winfo_children():
            widget.destroy()

    def show_login(self):
        self.clear_content()
        self.status_message.set("Login or create a new account to continue")

        card = tk.Frame(self.content, bg="white", bd=1, relief="groove")
        card.pack(fill="both", expand=True, padx=40, pady=20)

        tk.Label(card, text="Welcome back", font=("Segoe UI", 18, "bold"), bg="white").pack(pady=(20, 6))
        tk.Label(card, text="Sign in to start your quiz journey", bg="white").pack(pady=(0, 18))

        tk.Label(card, text="Username", bg="white").pack(anchor="w", padx=24)
        self.username_entry = tk.Entry(card, width=40)
        self.username_entry.pack(padx=24, pady=(2, 10))

        tk.Label(card, text="Password", bg="white").pack(anchor="w", padx=24)
        self.password_entry = tk.Entry(card, width=40, show="*")
        self.password_entry.pack(padx=24, pady=(2, 10))

        button_row = tk.Frame(card, bg="white")
        button_row.pack(pady=16)
        tk.Button(button_row, text="Login", width=14, command=self.handle_login, bg="#214d7a", fg="white").pack(side="left", padx=6)
        tk.Button(button_row, text="Register", width=14, command=self.handle_register, bg="#2d8a57", fg="white").pack(side="left", padx=6)

    def handle_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        if not username or not password:
            messagebox.showwarning("Missing details", "Please enter both username and password")
            return

        user = self._fetch_one("SELECT * FROM users WHERE username = %s", (username,)) if self.db_backend == "mysql" else self._fetch_one("SELECT * FROM users WHERE username = ?", (username,))
        if user and user["password"] == password:
            self.current_user = user
            self.status_message.set(f"Welcome back, {username}!")
            self.show_home()
        else:
            messagebox.showerror("Login failed", "Incorrect username or password")

    def handle_register(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        if not username or not password:
            messagebox.showwarning("Missing details", "Please enter both username and password")
            return

        existing = self._fetch_one("SELECT username FROM users WHERE username = %s", (username,)) if self.db_backend == "mysql" else self._fetch_one("SELECT username FROM users WHERE username = ?", (username,))
        if existing:
            messagebox.showwarning("Registration failed", "That username already exists")
            return

        if self.db_backend == "mysql":
            self._execute("INSERT INTO users (username, password, role) VALUES (%s, %s, %s)", (username, password, "player"))
        else:
            self._execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", (username, password, "player"))

        self.current_user = {"username": username, "password": password, "role": "player"}
        self.status_message.set(f"Account created for {username}")
        self.show_home()

    def show_home(self):
        self.clear_content()
        if self.current_user is None:
            self.show_login()
            return

        tk.Label(
            self.content,
            text=f"Hello, {self.current_user['username']}",
            font=("Segoe UI", 18, "bold"),
            bg="#f2f5ff",
            fg="#214d7a",
        ).pack(pady=(16, 8))

        subtitle = tk.Label(self.content, text="Choose a quiz mode, view the leaderboard, or manage questions", bg="#f2f5ff")
        subtitle.pack(pady=(0, 18))

        button_frame = tk.Frame(self.content, bg="#f2f5ff")
        button_frame.pack(pady=8)
        self.start_quiz_button = tk.Button(
            button_frame,
            text="Start Quiz",
            width=20,
            command=self.start_quiz,
            bg="#214d7a",
            fg="white",
            font=("Segoe UI", 11, "bold"),
        )
        self.start_quiz_button.pack(pady=6)
        tk.Button(button_frame, text="Quiz Settings", width=20, command=self.show_quiz_setup, bg="#4c6ef5", fg="white", font=("Segoe UI", 11, "bold")).pack(pady=6)
        tk.Button(button_frame, text="Leaderboard", width=20, command=self.show_leaderboard, bg="#2d8a57", fg="white", font=("Segoe UI", 11, "bold")).pack(pady=6)
        tk.Button(button_frame, text="My History", width=20, command=self.show_history, bg="#9b6d00", fg="white", font=("Segoe UI", 11, "bold")).pack(pady=6)
        if self.current_user.get("role") == "admin":
            tk.Button(button_frame, text="Admin Panel", width=20, command=self.show_admin_panel, bg="#6b3fa0", fg="white", font=("Segoe UI", 11, "bold")).pack(pady=6)
        tk.Button(button_frame, text="Logout", width=20, command=self.logout, bg="#a13d3d", fg="white", font=("Segoe UI", 11, "bold")).pack(pady=6)

    def show_quiz_setup(self):
        self.clear_content()
        self.status_message.set("Select a category and difficulty")

        card = tk.Frame(self.content, bg="white", bd=1, relief="groove")
        card.pack(fill="both", expand=True, padx=40, pady=24)

        tk.Label(card, text="Start a new quiz", font=("Segoe UI", 17, "bold"), bg="white").pack(pady=(18, 8))

        tk.Label(card, text="Category", bg="white").pack(anchor="w", padx=24, pady=(12, 2))
        categories = self._fetch_all("SELECT DISTINCT category FROM questions")
        category_names = [row["category"] for row in categories]
        category_names.insert(0, "All")
        self.category_box = ttk.Combobox(card, textvariable=self.category_filter, values=category_names, state="readonly", width=36)
        self.category_box.pack(padx=24, pady=(0, 10))
        self.category_filter.set(category_names[0])

        tk.Label(card, text="Difficulty", bg="white").pack(anchor="w", padx=24, pady=(8, 2))
        self.difficulty_box = ttk.Combobox(card, textvariable=self.difficulty_filter, values=["Any", "Easy", "Medium", "Hard"], state="readonly", width=36)
        self.difficulty_box.pack(padx=24, pady=(0, 20))
        self.difficulty_filter.set("Any")

        self.start_button = tk.Button(card, text="Start Quiz", width=18, command=self.start_quiz, bg="#214d7a", fg="white")
        self.start_button.pack(pady=8)
        tk.Button(card, text="Back", width=18, command=self.show_home, bg="#6b7280", fg="white").pack(pady=4)

    def start_quiz(self):
        category = self.category_filter.get() if hasattr(self, "category_filter") else "All"
        difficulty = self.difficulty_filter.get() if hasattr(self, "difficulty_filter") else "Any"

        query = "SELECT * FROM questions"
        params = []
        clauses = []
        if category != "All":
            clauses.append("category = %s")
            params.append(category)
        if difficulty != "Any":
            clauses.append("difficulty = %s")
            params.append(difficulty)
        if clauses:
            query += " WHERE " + " AND ".join(clauses)

        rows = self._fetch_all(query, params) if self.db_backend == "mysql" else self._fetch_all(query, params)
        if self.db_backend == "mysql":
            # normalize rows from the MySQL cursor
            rows = [row for row in rows]

        questions = []
        for row in rows:
            questions.append(
                {
                    "question": row["question"],
                    "options": json.loads(row["options"]),
                    "answer": row["answer"],
                    "category": row["category"],
                    "difficulty": row["difficulty"],
                }
            )

        if not questions:
            messagebox.showwarning("No questions", "No questions matched that category and difficulty")
            return

        random.shuffle(questions)
        self.current_questions = questions[:10]
        self.current_question_index = 0
        self.score = 0
        self.show_question()

    def show_question(self):
        self.clear_content()
        if self.current_question_index >= len(self.current_questions):
            self.finish_quiz()
            return

        question_data = self.current_questions[self.current_question_index]
        self.current_question_data = question_data
        self.time_left = self._time_limit_for(question_data.get("difficulty", "Medium"))

        card = tk.Frame(self.content, bg="white", bd=1, relief="groove")
        card.pack(fill="both", expand=True, padx=24, pady=20)

        tk.Label(card, text=f"Question {self.current_question_index + 1}/{len(self.current_questions)}", font=("Segoe UI", 14, "bold"), bg="white").pack(pady=(16, 6))
        tk.Label(card, text=f"Category: {question_data['category']} | Difficulty: {question_data['difficulty']}", bg="white", fg="#5b6472").pack()
        tk.Label(card, text=question_data["question"], font=("Segoe UI", 14), bg="white", wraplength=760, justify="center").pack(pady=(18, 12))

        self.timer_var = tk.StringVar(value=f"Time left: {self.time_left}s")
        tk.Label(card, textvariable=self.timer_var, font=("Segoe UI", 12, "bold"), bg="white", fg="#a13d3d").pack(pady=(0, 8))

        button_frame = tk.Frame(card, bg="white")
        button_frame.pack(pady=10)

        for index, option in enumerate(question_data["options"], start=1):
            tk.Button(
                button_frame,
                text=f"{index}. {option}",
                width=38,
                command=lambda option_text=option: self.answer_question(option_text),
                bg="#f1f5ff",
                fg="#1f2937",
                font=("Segoe UI", 11),
            ).pack(pady=4)

        self._start_timer()

    def _start_timer(self):
        self._stop_timer()
        self._update_timer_label()
        self.after_id = self.root.after(1000, self._tick_timer)

    def _stop_timer(self):
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def _tick_timer(self):
        self.time_left -= 1
        if self.time_left <= 0:
            self._stop_timer()
            self.answer_question(None)
            return
        self._update_timer_label()
        self.after_id = self.root.after(1000, self._tick_timer)

    def _update_timer_label(self):
        if hasattr(self, "timer_var"):
            self.timer_var.set(f"Time left: {self.time_left}s")

    def answer_question(self, selected_answer):
        self._stop_timer()
        correct_answer = self.current_question_data["answer"]
        if selected_answer == correct_answer:
            self.score += 1
        self.current_question_index += 1
        self.show_question()

    def finish_quiz(self):
        total_questions = len(self.current_questions)
        percentage = round((self.score / total_questions) * 100, 2) if total_questions else 0.0
        self._save_result(percentage)
        self.clear_content()

        card = tk.Frame(self.content, bg="white", bd=1, relief="groove")
        card.pack(fill="both", expand=True, padx=28, pady=24)

        tk.Label(card, text="Quiz Complete", font=("Segoe UI", 18, "bold"), bg="white").pack(pady=(16, 8))
        tk.Label(card, text=f"Score: {self.score}/{total_questions}", font=("Segoe UI", 15), bg="white").pack(pady=4)
        tk.Label(card, text=f"Percentage: {percentage:.2f}%", font=("Segoe UI", 15), bg="white").pack(pady=4)
        performance = self._performance_label(percentage)
        tk.Label(card, text=performance, font=("Segoe UI", 13), bg="white", fg="#2d8a57").pack(pady=(8, 10))

        button_frame = tk.Frame(card, bg="white")
        button_frame.pack(pady=10)
        tk.Button(button_frame, text="View Leaderboard", command=self.show_leaderboard, bg="#214d7a", fg="white").pack(side="left", padx=6)
        tk.Button(button_frame, text="My History", command=self.show_history, bg="#9b6d00", fg="white").pack(side="left", padx=6)
        tk.Button(button_frame, text="Main Menu", command=self.show_home, bg="#6b7280", fg="white").pack(side="left", padx=6)

    def _save_result(self, percentage):
        if self.current_user is None:
            return
        category = self.current_questions[0]["category"] if self.current_questions else "General"
        difficulty = self.current_questions[0]["difficulty"] if self.current_questions else "Medium"
        if self.db_backend == "mysql":
            self._execute(
                "INSERT INTO quiz_results (username, category, difficulty, score, total_questions, percentage) VALUES (%s, %s, %s, %s, %s, %s)",
                (self.current_user["username"], category, difficulty, self.score, len(self.current_questions), percentage),
            )
        else:
            self._execute(
                "INSERT INTO quiz_results (username, category, difficulty, score, total_questions, percentage) VALUES (?, ?, ?, ?, ?, ?)",
                (self.current_user["username"], category, difficulty, self.score, len(self.current_questions), percentage),
            )

    def show_leaderboard(self):
        self.clear_content()
        self.status_message.set("Top performers")
        card = tk.Frame(self.content, bg="white", bd=1, relief="groove")
        card.pack(fill="both", expand=True, padx=24, pady=24)

        tk.Label(card, text="Leaderboard", font=("Segoe UI", 17, "bold"), bg="white").pack(pady=(16, 6))
        tree = ttk.Treeview(card, columns=("rank", "player", "category", "difficulty", "score", "percentage"), show="headings")
        tree.heading("rank", text="Rank")
        tree.heading("player", text="Player")
        tree.heading("category", text="Category")
        tree.heading("difficulty", text="Difficulty")
        tree.heading("score", text="Score")
        tree.heading("percentage", text="Percentage")
        tree.column("rank", width=60, anchor="center")
        tree.column("player", width=160)
        tree.column("category", width=140)
        tree.column("difficulty", width=110)
        tree.column("score", width=80, anchor="center")
        tree.column("percentage", width=100, anchor="center")
        tree.pack(fill="both", expand=True, padx=16, pady=16)

        rows = self._fetch_all(
            "SELECT username, category, difficulty, score, total_questions, percentage FROM quiz_results ORDER BY percentage DESC, score DESC LIMIT 10"
        )
        for index, row in enumerate(rows, start=1):
            tree.insert("", "end", values=(index, row["username"], row["category"], row["difficulty"], row["score"], f"{row['percentage']:.2f}%"))

        tk.Button(card, text="Back", command=self.show_home, bg="#6b7280", fg="white").pack(pady=(0, 12))

    def show_history(self):
        self.clear_content()
        self.status_message.set("Your recent quiz attempts")
        card = tk.Frame(self.content, bg="white", bd=1, relief="groove")
        card.pack(fill="both", expand=True, padx=24, pady=24)

        tk.Label(card, text="Quiz History", font=("Segoe UI", 17, "bold"), bg="white").pack(pady=(16, 6))
        tree = ttk.Treeview(card, columns=("date", "category", "difficulty", "score", "percentage"), show="headings")
        tree.heading("date", text="Date")
        tree.heading("category", text="Category")
        tree.heading("difficulty", text="Difficulty")
        tree.heading("score", text="Score")
        tree.heading("percentage", text="Percentage")
        tree.column("date", width=140)
        tree.column("category", width=150)
        tree.column("difficulty", width=110)
        tree.column("score", width=80, anchor="center")
        tree.column("percentage", width=100, anchor="center")
        tree.pack(fill="both", expand=True, padx=16, pady=16)

        rows = self._fetch_all(
            "SELECT finished_at, category, difficulty, score, total_questions, percentage FROM quiz_results WHERE username = %s ORDER BY finished_at DESC LIMIT 10",
            (self.current_user["username"],),
        ) if self.db_backend == "mysql" else self._fetch_all(
            "SELECT finished_at, category, difficulty, score, total_questions, percentage FROM quiz_results WHERE username = ? ORDER BY finished_at DESC LIMIT 10",
            (self.current_user["username"],),
        )
        for row in rows:
            tree.insert("", "end", values=(row["finished_at"], row["category"], row["difficulty"], row["score"], f"{row['percentage']:.2f}%"))

        self._draw_history_chart(card, rows)
        tk.Button(card, text="Back", command=self.show_home, bg="#6b7280", fg="white").pack(pady=(0, 12))

    def _draw_history_chart(self, parent, rows):
        canvas = tk.Canvas(parent, height=180, bg="#f9fbff", highlightthickness=0)
        canvas.pack(fill="x", padx=16, pady=(0, 8))
        if not rows:
            canvas.create_text(120, 90, text="No history yet", anchor="w")
            return

        max_value = max(float(row["percentage"]) for row in rows) if rows else 100
        width = 720
        left_margin = 40
        chart_height = 120
        bar_width = 40
        gap = 20
        for index, row in enumerate(rows):
            value = float(row["percentage"])
            bar_height = int((value / max_value) * chart_height) if max_value else 0
            x0 = left_margin + index * (bar_width + gap)
            y0 = 150 - bar_height
            x1 = x0 + bar_width
            y1 = 150
            canvas.create_rectangle(x0, y0, x1, y1, fill="#214d7a")
            canvas.create_text((x0 + x1) / 2, 160, text=f"{index + 1}")
            canvas.create_text((x0 + x1) / 2, y0 - 8, text=f"{value:.0f}%")
        canvas.create_line(20, 150, width + 20, 150, fill="#999")

    def show_admin_panel(self):
        if self.current_user is None or self.current_user.get("role") != "admin":
            messagebox.showerror("Access denied", "Only admins can access this panel")
            return
        self.clear_content()
        card = tk.Frame(self.content, bg="white", bd=1, relief="groove")
        card.pack(fill="both", expand=True, padx=24, pady=24)

        tk.Label(card, text="Admin Panel", font=("Segoe UI", 17, "bold"), bg="white").pack(pady=(16, 8))
        tk.Label(card, text="Add a new quiz question", bg="white").pack(pady=(0, 8))

        fields = [
            ("Category", "Python"),
            ("Difficulty", "Easy"),
            ("Question", ""),
            ("Options (comma separated)", ""),
            ("Correct answer", ""),
        ]
        self.admin_entries = {}
        for label, default in fields:
            tk.Label(card, text=label, bg="white").pack(anchor="w", padx=24, pady=(8, 2))
            entry = tk.Entry(card, width=60)
            entry.insert(0, default)
            entry.pack(padx=24, pady=(0, 4))
            self.admin_entries[label.lower().replace(" ", "_")] = entry

        tk.Button(card, text="Save Question", command=self.add_question, bg="#2d8a57", fg="white").pack(pady=12)
        tk.Button(card, text="Back", command=self.show_home, bg="#6b7280", fg="white").pack(pady=4)

    def add_question(self):
        category = self.admin_entries["category"].get().strip()
        difficulty = self.admin_entries["difficulty"].get().strip()
        question = self.admin_entries["question"].get().strip()
        options_text = self.admin_entries["options_comma_separated"].get().strip()
        answer = self.admin_entries["correct_answer"].get().strip()

        if not all([category, difficulty, question, options_text, answer]):
            messagebox.showwarning("Missing fields", "Please fill every field before saving")
            return

        options = [item.strip() for item in options_text.split(",") if item.strip()]
        if len(options) < 2:
            messagebox.showwarning("Invalid options", "Please provide at least two options")
            return

        if self.db_backend == "mysql":
            self._execute(
                "INSERT INTO questions (category, difficulty, question, options, answer, created_by) VALUES (%s, %s, %s, %s, %s, %s)",
                (category, difficulty, question, json.dumps(options), answer, self.current_user["username"]),
            )
        else:
            self._execute(
                "INSERT INTO questions (category, difficulty, question, options, answer, created_by) VALUES (?, ?, ?, ?, ?, ?)",
                (category, difficulty, question, json.dumps(options), answer, self.current_user["username"]),
            )

        messagebox.showinfo("Question added", "Question has been added to the quiz bank")
        self.show_admin_panel()

    def logout(self):
        self.current_user = None
        self.show_login()

    def _fetch_one(self, query, params=()):
        connection = self._create_connection()
        cursor = connection.cursor(dictionary=True) if self.db_backend == "mysql" else connection.cursor()
        cursor.execute(query, params)
        row = cursor.fetchone()
        if self.db_backend != "mysql" and row is not None:
            columns = [description[0] for description in cursor.description]
            row = dict(zip(columns, row))
        cursor.close()
        connection.close()
        return row

    def _fetch_all(self, query, params=()):
        connection = self._create_connection()
        cursor = connection.cursor(dictionary=True) if self.db_backend == "mysql" else connection.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        if self.db_backend != "mysql":
            columns = [description[0] for description in cursor.description]
            rows = [dict(zip(columns, row)) for row in rows]
        cursor.close()
        connection.close()
        return rows

    def _execute(self, query, params=()):
        connection = self._create_connection()
        cursor = connection.cursor(dictionary=True) if self.db_backend == "mysql" else connection.cursor()
        cursor.execute(query, params)
        connection.commit()
        cursor.close()
        connection.close()

    def _create_connection(self):
        if self.db_backend == "mysql":
            try:
                connection = mysql.connector.connect(
                    host="localhost",
                    user="root",
                    password="",
                    connect_timeout=3,
                )
                cursor = connection.cursor()
                cursor.execute("CREATE DATABASE IF NOT EXISTS quiz_app")
                connection.commit()
                cursor.close()
                connection.close()
            except Exception:
                self.db_backend = "sqlite"
                return sqlite3.connect(DB_PATH)

            return mysql.connector.connect(
                host="localhost",
                user="root",
                password="",
                database="quiz_app",
                autocommit=True,
            )
        return sqlite3.connect(DB_PATH)

    def _time_limit_for(self, difficulty):
        mapping = {"Easy": 15, "Medium": 20, "Hard": 25}
        return mapping.get(difficulty, 20)

    def _performance_label(self, percentage):
        if percentage >= 80:
            return "Excellent performance!"
        if percentage >= 60:
            return "Great job!"
        if percentage >= 40:
            return "Good effort!"
        return "Keep practicing!"


def main():
    root = tk.Tk()
    app = QuizApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
