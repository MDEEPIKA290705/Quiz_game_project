# Quiz Master

Quiz Master is a Tkinter-based desktop quiz application with user authentication, multiple quiz categories, difficulty levels, a countdown timer, leaderboard tracking, quiz history, and an admin panel for adding questions.

## Features

- Login and registration
- Quiz categories such as Python, Java, DBMS, and GK
- Easy, Medium, and Hard difficulty levels
- Timer for each question
- Leaderboard for top scores
- Saved quiz history and performance chart
- Admin panel to add new questions
- Local SQLite database support

## Project Files

- `quiz_game.py` - Main Tkinter application
- `questions.json` - Quiz question data
- `quiz_app.db` - SQLite database created automatically on first run

## Requirements

- Python 3.8+
- tkinter (included with most Python installs)

## How to Run

1. Open a terminal in the project folder.
2. Run:

```bash
python quiz_game.py
```

## Default Admin Account

- Username: `admin`
- Password: `admin123`

## Notes

- The app uses SQLite by default for local use.
- If MySQL is available and configured, it can be used as an alternative backend.
