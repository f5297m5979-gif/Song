{\rtf1\ansi\ansicpg950\cocoartf2870
\cocoatextscaling0\cocoaplatform0{\fonttbl\f0\fswiss\fcharset0 Helvetica;}
{\colortbl;\red255\green255\blue255;}
{\*\expandedcolortbl;;}
\paperw11900\paperh16840\margl1440\margr1440\vieww11520\viewh8400\viewkind0
\pard\tx720\tx1440\tx2160\tx2880\tx3600\tx4320\tx5040\tx5760\tx6480\tx7200\tx7920\tx8640\pardirnatural\partightenfactor0

\f0\fs24 \cf0 import os\
import json\
import uuid\
import tempfile\
from fastapi import FastAPI, HTTPException\
from fastapi.middleware.cors import CORSMiddleware\
from pydantic import BaseModel\
import yt_dlp\
from google import genai\
from google.genai import types\
\
app = FastAPI(title="YouTube AI Lyrics & Translator API")\
\
# \uc0\u20801 \u35377 \u21069 \u31471 \u32178 \u38913 \u36328 \u22495 \u21628 \u21483 \u65288 \u19978 \u32218 \u24460 \u21487 \u23559  "*" \u25913 \u28858 \u20320 \u22021  Vercel \u32178 \u22336 \u20197 \u21152 \u24375 \u23433 \u20840 \u65289 \
app.add_middleware(\
    CORSMiddleware,\
    allow_origins=["*"],\
    allow_credentials=True,\
    allow_methods=["*"],\
    allow_headers=["*"],\
)\
\
# \uc0\u24478 \u20282 \u26381 \u22120 \u29872 \u22659 \u35722 \u25976 \u35712 \u21462  API Key\
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")\
if not GEMINI_API_KEY:\
    raise RuntimeError("\uc0\u35531 \u20808 \u35373 \u23450  GEMINI_API_KEY \u29872 \u22659 \u35722 \u25976 ")\
\
client = genai.Client(api_key=GEMINI_API_KEY)\
\
\
class TranslateRequest(BaseModel):\
    youtube_url: str\
    target_language: str = "\uc0\u27888 \u25991  (Thai)"\
\
\
@app.get("/")\
def health_check():\
    return \{"status": "ok", "message": "AI Lyrics Backend is running"\}\
\
\
@app.post("/api/youtube-translate")\
def youtube_translate(req: TranslateRequest):\
    temp_dir = tempfile.gettempdir()\
    file_id = str(uuid.uuid4())\
    output_template = os.path.join(temp_dir, f"\{file_id\}.%(ext)s")\
    downloaded_file = None\
\
    try:\
        # 1. \uc0\u35373 \u23450  yt-dlp \u21443 \u25976 \u65288 \u30452 \u25509 \u25235  m4a \u38899 \u36556 \u65292 \u20813 \u35037  ffmpeg\u65289 \
        ydl_opts = \{\
            "format": "bestaudio[ext=m4a]/bestaudio",\
            "outtmpl": output_template,\
            "noplaylist": True,\
            "quiet": True,\
            "no_warnings": True,\
        \}\
\
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:\
            info = ydl.extract_info(req.youtube_url, download=False)\
            duration = info.get("duration", 0)\
\
            # \uc0\u23433 \u20840 \u38450 \u35703 \u65306 \u38480 \u21046 \u24433 \u29255 \u38263 \u24230 \u26368 \u22810  10 \u20998 \u37912 \u65292 \u38450 \u27490 \u34987 \u20154 \u36028  3 \u23567 \u26178 \u24433 \u29255 \u32791 \u30433 \u38989 \u24230 \
            if duration > 600:\
                raise HTTPException(\
                    status_code=400,\
                    detail="\uc0\u24433 \u29255 \u38263 \u24230 \u36229 \u36942  10 \u20998 \u37912 \u65292 \u35531 \u36028 \u19978 \u19968 \u33324 \u27468 \u26354 \u36899 \u32080 \u12290 "\
                )\
\
            video_title = info.get("title", "\uc0\u26410 \u30693 \u27468 \u26354 ")\
            uploader = info.get("uploader", "\uc0\u26410 \u30693 \u38971 \u36947 ")\
            description = (info.get("description") or "")[:400]\
\
            # \uc0\u27491 \u24335 \u19979 \u36617 \u32020 \u38899 \u35338 \
            ydl.download([req.youtube_url])\
            downloaded_file = ydl.prepare_filename(info)\
\
        if not downloaded_file or not os.path.exists(downloaded_file):\
            raise HTTPException(status_code=500, detail="\uc0\u28961 \u27861 \u24478  YouTube \u25847 \u21462 \u38899 \u35338 \u27284 \u26696 ")\
\
        # 2. \uc0\u19978 \u20659 \u38899 \u27284 \u33267  Gemini Files API\
        uploaded_audio = client.files.upload(file=downloaded_file)\
\
        # 3. \uc0\u25351 \u31034  Gemini \u32893 \u27468 \u23531 \u35422 \u12289 \u20597 \u28204  AI \u27468 \u20006 \u32763 \u35695 \
        prompt = f"""\
        \uc0\u20320 \u26159 \u19968 \u20301 \u23560 \u26989 \u38899 \u27138 \u32893 \u23531 \u21729 \u33287 \u22810 \u35486 \u35328 \u27468 \u35422 \u32763 \u35695 \u23560 \u23478 \u12290 \
        \uc0\u35531 \u20180 \u32048 \u32838 \u32893 \u36889 \u39318 \u27468 \u26354 \u30340 \u38899 \u35338 \u20839 \u23481 \u65292 \u20006 \u21443 \u32771 \u20197 \u19979  YouTube \u24433 \u29255 \u36039 \u35338 \u65306 \
        - \uc0\u24433 \u29255 \u27161 \u38988 \u65306 \{video_title\}\
        - \uc0\u38971 \u36947 \u21517 \u31281 \u65306 \{uploader\}\
        - \uc0\u31777 \u20171 \u25688 \u35201 \u65306 \{description\}\
\
        \uc0\u35531 \u23436 \u25104 \u20197 \u19979 \u20219 \u21209 \u20006 \u22196 \u26684 \u20197  JSON \u26684 \u24335 \u22238 \u20659 \u65306 \
        1. \uc0\u32893 \u23531 \u20986 \u27468 \u26354 \u20013 \u21809 \u20986 \u30340 \u23436 \u25972 \u36880 \u21477 \u27468 \u35422 \u65288 \u20445 \u30041 \u21407 \u21809 \u35486 \u35328 \u65292 \u20363 \u22914 \u31925 \u35486 \u12289 \u22283 \u35486 \u12289 \u33521 \u25991 \u12289 \u26085 \u25991 \u31561 \u65292 \u19981 \u35201 \u28431 \u25481 \u21103 \u27468 \u65289 \u12290 \
        2. \uc0\u21028 \u26039 \u36889 \u39318 \u27468 \u26159 \u21542 \u28858 \u12300 AI \u29983 \u25104 \u27468 \u26354 \u12301 \u25110 \u12300 AI \u32763 \u21809 \u12301 \u65288 \u21443 \u32771 \u27161 \u38988 /\u31777 \u20171 \u26159 \u21542 \u26377  Suno\u12289 Udio\u12289 AI Cover \u31561 \u23383 \u30524 \u65292 \u20197 \u21450 \u20154 \u32882 \u30340 \u38651 \u23376 \u21512 \u25104 \u27867 \u38899 \u33287 \u25563 \u27683 \u29305 \u24501 \u65289 \u12290 \
        3. \uc0\u23559 \u27599 \u19968 \u21477 \u27468 \u35422 \u33258 \u28982 \u12289 \u27969 \u26274 \u19988 \u31526 \u21512 \u27468 \u26354 \u24847 \u22659 \u22320 \u32763 \u35695 \u25104 \u12300 \{req.target_language\}\u12301 \u12290 \
\
        \uc0\u24517 \u38920 \u22196 \u26684 \u36981 \u23432 \u20197 \u19979  JSON \u32080 \u27083 \u65306 \
        \{\{\
            "song_title": "\uc0\u25972 \u29702 \u24460 \u30340 \u27468 \u21517 ",\
            "artist": "\uc0\u27468 \u25163 \u25110 \u21109 \u20316 \u32773 \u21517 \u31281 ",\
            "is_ai_song": true \uc0\u25110  false,\
            "ai_reason": "\uc0\u33509 \u28858  AI \u27468 \u65292 \u31777 \u30701 \u35498 \u26126 \u21028 \u26039 \u21407 \u22240 \u65288 \u32321 \u39636 \u20013 \u25991 \u65289 \u65292 \u21542 \u21063 \u30041 \u31354 \u23383 \u20018 ",\
            "lyrics": [\
                \{\{\
                    "original": "\uc0\u31532 \u19968 \u21477 \u21407 \u27468 \u35422 ",\
                    "translated": "\uc0\u31532 \u19968 \u21477  \{req.target_language\} \u32763 \u35695 "\
                \}\}\
            ]\
        \}\}\
        """\
\
        response = client.models.generate_content(\
            model="gemini-2.5-flash",\
            contents=[uploaded_audio, prompt],\
            config=types.GenerateContentConfig(\
                response_mime_type="application/json",\
                temperature=0.2,\
            ),\
        )\
\
        # \uc0\u28165 \u29702  Gemini \u38642 \u31471 \u26283 \u23384 \u27284 \
        client.files.delete(name=uploaded_audio.name)\
\
        result_data = json.loads(response.text)\
        return result_data\
\
    except HTTPException as he:\
        raise he\
    except Exception as e:\
        raise HTTPException(status_code=500, detail=f"\uc0\u34389 \u29702 \u22833 \u25943 \u65306 \{str(e)\}")\
    finally:\
        # \uc0\u30906 \u20445 \u21034 \u38500 \u20282 \u26381 \u22120 \u26412 \u22320 \u26283 \u23384 \u38899 \u27284 \u65292 \u36991 \u20813 \u20308 \u29992 \u30828 \u30879 \u31354 \u38291 \
        if downloaded_file and os.path.exists(downloaded_file):\
            try:\
                os.remove(downloaded_file)\
            except OSError:\
                pass}