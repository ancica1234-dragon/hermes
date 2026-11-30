#!/bin/zsh
lsof -ti:8000 | xargs kill -9 2>/dev/null
lsof -ti:5173 | xargs kill -9 2>/dev/null
sleep 1
cd /Users/bullocha/Code/hermes
source venv/bin/activate
uvicorn backend.main:app --reload --port 8000 &
sleep 5
cd /Users/bullocha/Code/hermes/frontend
npm run dev &
sleep 3
open http://localhost:5173
