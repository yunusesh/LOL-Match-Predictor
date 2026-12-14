LOL Match predictor for SWE CS 370

# League of Legends Match Predictor

A web-based League of Legends draft simulator and match outcome predictor that uses machine learning to estimate team win probabilities based on champion selections, rune paths, and summoner spells.

The application helps players explore team compositions, identify potential draft improvements, and practice drafting against an AI opponent.

## Features

- **Real-Time Win Prediction:** Dynamically updates team win probabilities as draft selections are made.
- **Interactive Draft Simulator:** Select champions, rune paths, and summoner spells for both teams.
- **Draft Recommendations:** Generates potential draft adjustments to improve a team's predicted chances of winning.
- **AI Draft Practice:** Practice drafting against an AI opponent using two difficulty modes:
  - **Random:** Randomly selects available champions.
  - **Optimal:** Uses the prediction model to evaluate champion selections.
- **Pick and Ban System:** Enforces draft turns, champion availability, and selection restrictions.
- **Draft Summary:** Displays predicted match outcomes after completing a draft.

## Technology Stack

| Frontend | Backend | Machine Learning |
|---|---|---|
| React | Python | Random Forest |
| JavaScript | FastAPI | Decision Trees |
| Vite | REST API | Feature Encoding |
| CSS | Uvicorn | Historical Match Data |
| Riot Data Dragon | | |

## Dataset

The prediction model uses a historical dataset containing approximately 100,000 ranked League of Legends matches from Patch 25.14.

The model utilizes champion selections, team assignments, player roles, rune paths, and summoner spells to predict match outcomes.

[League of Legends Ranked Games Dataset — Kaggle](https://www.kaggle.com/datasets/californianbill/patch-25-14-lol-league-of-legends-ranked-games)

## System Architecture

The application follows a combination of Client-Server and Model-View-Controller (MVC) architecture.

- **Frontend:** Handles user interactions, draft visualization, and prediction displays.
- **Backend:** Manages draft sessions, validates selections, processes API requests, and generates recommendations.
- **Machine Learning Model:** Encodes draft information into feature vectors and generates win probabilities using a Random Forest classifier.

## Project Structure

    LOL-Match-Predictor/
    ├── backend/
    │   ├── design_docs/
    │   ├── scripts/
    │   └── src/
    │       ├── controllers/
    │       ├── model/
    │       └── random_forest/
    ├── frontend/
    │   └── src/
    │       ├── assets/
    │       ├── components/
    │       ├── services/
    │       ├── App.jsx
    │       └── App.css
    ├── tests/
    ├── requirements.txt
    └── README.md

## Getting Started

### Backend Dependencies

    pip install -r requirements.txt

### Frontend

    cd frontend
    npm install
    npm run dev

### Local Development

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- API Documentation: http://localhost:8000/docs

The backend must be running for predictions, recommendations, and AI draft practice to function.

## Future Improvements

- Import historical matches into the draft simulator.
- Restart and replay AI draft sessions.
- Improve recommendation synchronization.
- Further evaluate model accuracy and performance.
- Improve responsive design and user experience.

## About

Developed as a collaborative Software Engineering course project at Queens College, combining full-stack web development, software architecture, and machine learning.

This project is an educational application and is not affiliated with or endorsed by Riot Games.
