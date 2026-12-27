import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import pyfiglet

from db import init_db, save_analysis, list_analyses, save_event
from models import AnalyzeRequest, TrackRequest

from config import get_settings

settings = get_settings()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,        # 不再写死 localhost
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
init_db()

@app.middleware("http")
async def attach_session(request: Request, call_next):
    sid = request.cookies.get("session_id")
    is_new = sid is None
    if is_new:
        sid = uuid.uuid4().hex

    request.state.session_id = sid
    response = await call_next(request)

    if is_new:
        response.set_cookie(
            key="session_id",
            value=sid,
            httponly=True,
            max_age=7 * 24 * 3600,
            samesite="lax",
        )
    return response


profile = {
    "heroTitle": "关于我",
    "heroSubtitle": "项目，创意，灵感，心得，我的作品",
}



@app.get("/api/me")
def me(request: Request):
    return {"session_id": request.state.session_id}

@app.get("/api/history")
def history(request: Request):
    return list_analyses(request.state.session_id)

@app.post("/api/track")
def track(req: TrackRequest, request: Request):
    save_event(req.event, req.props, request.state.session_id)
    return {"ok": True}

@app.post("/api/analyze")
def analyze(req: AnalyzeRequest, request: Request):
    text = req.text
    score = 0.5
    label = "偏平静"
    pinyin = "（模块 6 再说）"
    art = pyfiglet.figlet_format(text)

    save_analysis(text, score, label, pinyin, art, request.state.session_id)

    return {
        "text": text,
        "score": score,
        "label": label,
        "art": art,
        "pinyin": pinyin,
    }