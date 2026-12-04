"""Mnémo's voice, recorded once before the visit (Ahmed, 04-12: no live speech-to-speech).

Every line Mnémo says is written here from content/exhibits.json and content/quiz.json, spoken by
Gemini TTS on Vertex in a deep, slow museum voice, saved as public/assets/voix/<key>.mp3, and listed
with its exact words in content/voix.json (the subtitles). Nothing is generated during the visit.

  python tools/voix.py plan             # list the lines, no call
  python tools/voix.py speak [key ...]  # record the missing ones (or the keys given)
  python tools/voix.py ask              # write the « Demandez à Mnémo » answers (checked by code)

Token: $VERTEX_TOKEN, else `gcloud auth print-access-token`. Calls are sequential (quota shared).
"""
import base64, json, os, re, subprocess, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'public', 'assets', 'voix')
DATA = json.load(open(os.path.join(ROOT, 'content', 'exhibits.json')))
QUIZ = json.load(open(os.path.join(ROOT, 'content', 'quiz.json')))
ASK_FILE = os.path.join(ROOT, 'content', 'questions-mnemo.json')
PROJECT = 'gen-lang-client-0638565405'
TTS = f'https://aiplatform.googleapis.com/v1/projects/{PROJECT}/locations/global/publishers/google/models/gemini-3.8-flash-tts:generateContent'
LLM = f'https://aiplatform.googleapis.com/v1/projects/{PROJECT}/locations/global/publishers/google/models/gemini-3.8-flash:generateContent'
VOICE = os.getenv('VOIX', 'Charon')   # deep, slow male voice (heard back by transcription: « grave, lente et posée »)
TAG = os.getenv('TON', '[warmly]')
STYLE_SYS = ("Tu es Mnémo, le guide d'un musée la nuit. Lis le texte EXACTEMENT, sans rien ajouter, "
             "d'une voix grave, lente et chaleureuse, avec émerveillement.")
CHIFFRES = ['Un', 'Deux', 'Trois', 'Quatre']


def lines():
    """key → the exact words Mnémo says (also the subtitles)."""
    L = {
        'bienvenue': "Bonsoir. Je suis Mnémo, la chouette archiviste du musée. Nous sommes en 2046, et les souvenirs des réussites humaines s'effacent. Marchez avec les flèches, regardez autour de vous, et touchez une œuvre : je vous raconte son histoire.",
        'bonne-reponse': "Bonne réponse ! Vous gagnez un crédit. La porte s'ouvre.",
        'mauvaise-reponse': "Pas tout à fait. Mais un musée ne ferme jamais sa porte à un visiteur curieux : entrez.",
        'credit': "Vous utilisez un crédit. La porte s'ouvre.",
        'fin': "Vous avez traversé quarante ans de réussites. Merci d'avoir sauvé leur mémoire avec moi.",
    }
    for r in DATA['rooms']:
        if r['id'] == 'temporaire':
            continue
        name = 'Le hall' if r['id'] == 'hall' else r['title'].replace(' — ', '. ')
        L[f"salle-{r['id']}"] = f"{name}. {r['intro']}"
    for e in DATA['exhibits']:
        L[f"oeuvre-{e['id']}"] = f"{e['title']}, {e['year']}. {e['long']}"
    for room, qs in QUIZ.items():
        for i, q in enumerate(qs):
            choix = ' '.join(f"{CHIFFRES[k]} : {c}." for k, c in enumerate(q['choices']))
            L[f'q-{room}-{i}'] = f"Avant de passer cette porte, une question. {q['question']} {choix}"
            L[f'r-{room}-{i}'] = f"La bonne réponse était : {q['choices'][q['answer']]}. {q['explanation']}"
    if os.path.exists(ASK_FILE):
        for oid, qa in json.load(open(ASK_FILE)).items():
            for k, x in enumerate(qa):
                L[f'ask-{oid}-{k}'] = x['answer']
    return L


def token():
    t = os.getenv('VERTEX_TOKEN')
    return t or subprocess.check_output(['gcloud', 'auth', 'print-access-token'], text=True).strip()


def post(url, body, tok, tries=8):
    for k in range(tries):
        req = urllib.request.Request(url, json.dumps(body).encode(), {'Authorization': f'Bearer {tok}', 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except urllib.error.HTTPError as err:
            if err.code in (429, 500, 503) and k < tries - 1:
                time.sleep(10 * (k + 1)); continue   # 429 met 04-12 at ~40 calls/min: quota shared with Opta
            raise RuntimeError(f'HTTP {err.code}: {err.read()[:300]!r}')


def speak(keys):
    os.makedirs(OUT, exist_ok=True)
    L, tok = lines(), token()
    todo = keys or [k for k in L if not os.path.exists(os.path.join(OUT, f'{k}.mp3'))]
    for k in todo:
        t0 = time.time()
        # The style goes in the system instruction: put before the text, it was READ ALOUD (measured 04-12).
        # A style sentence before the text was READ ALOUD, and TTS refuses a systemInstruction (400), both
        # measured 04-12: only a bracket tag sets the tone (as in docagent/app/voice.py).
        body = {'contents': [{'role': 'user', 'parts': [{'text': f"{TAG} {L[k]}"}]}],
                'generationConfig': {'responseModalities': ['AUDIO'], 'speechConfig': {
                    'languageCode': 'fr-FR', 'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': VOICE}}}}}
        d = post(TTS, body, tok)
        pcm = b''.join(base64.b64decode(p['inlineData']['data']) for p in d['candidates'][0]['content']['parts'] if 'inlineData' in p)
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', '-',
                        '-b:a', '56k', os.path.join(OUT, f'{k}.mp3')], input=pcm, check=True)
        print(f'{k}: {len(pcm) / 48000:.1f} s of voice in {time.time() - t0:.1f} s', flush=True)
        time.sleep(2)  # stay gentle on the shared quota
    json.dump({k: v for k, v in L.items()}, open(os.path.join(ROOT, 'content', 'voix.json'), 'w'), ensure_ascii=False, indent=1)


NUM = re.compile(r'\d[\d\s.,]*')
def nums(s): return {re.sub(r'[\s.,]', '', n) for n in NUM.findall(s)}
def names(s): return {w for w in re.findall(r"\b[A-ZÉÈ][\wéèêàâîïôûç'-]{2,}", s)}


def check(answer, source):
    """Valid = every number and every capitalised name of the answer is in the exhibit's own text."""
    bad = [n for n in nums(answer) if n not in nums(source)]
    first = {m.group(1) for m in re.finditer(r"(?:^|[.!?]\s+)([A-ZÉÈ][\w'-]*)", answer)}  # sentence starts are not names
    bad += [w for w in names(answer) - first if w not in source]
    return bad


def ask():
    tok, out = token(), {}
    for e in DATA['exhibits']:
        src = f"{e['title']} ({e['year']}). {e['short']} {e['long']}"
        prompt = ("Texte d'une œuvre de musée :\n<<<\n" + src + "\n>>>\n"
                  "Écris 2 questions qu'un visiteur curieux poserait (8 mots max chacune) et leur réponse "
                  "(2 phrases courtes max, dites par Mnémo, guide du musée). Une réponse valide n'utilise QUE des faits "
                  "du texte : aucun nombre, nom ou date qui n'y est pas. " +
                  ("C'est de l'anticipation : dis-le au futur ou au conditionnel. " if e['fiction'] else '') +
                  'JSON seul : [{"question": "...", "answer": "..."}]')
        d = post(LLM, {'contents': [{'role': 'user', 'parts': [{'text': prompt}]}],
                       'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0.3,
                                            'thinkingConfig': {'thinkingLevel': 'low'}}}, tok)
        qa = json.loads(d['candidates'][0]['content']['parts'][0]['text'])
        kept = []
        for x in qa[:2]:
            bad = check(x['answer'], src)
            print(('KEEP ' if not bad else f'DROP {bad} ') + f"{e['id']}: {x['question']} → {x['answer']}", flush=True)
            if not bad:
                kept.append({'question': x['question'], 'answer': x['answer']})
        out[e['id']] = kept
    json.dump(out, open(ASK_FILE, 'w'), ensure_ascii=False, indent=1)


def verify(keys):
    """Transcribe recorded clips and compare word sets with the text: catches read-aloud instructions or skipped lines."""
    L, tok = lines(), token()
    for k in keys or [k for k in L if os.path.exists(os.path.join(OUT, f'{k}.mp3'))]:
        time.sleep(1)
        a = base64.b64encode(open(os.path.join(OUT, f'{k}.mp3'), 'rb').read()).decode()
        d = post(LLM, {'contents': [{'role': 'user', 'parts': [{'inlineData': {'mimeType': 'audio/mpeg', 'data': a}},
                                                               {'text': 'Transcris mot pour mot, rien d\'autre.'}]}]}, tok)
        heard = d['candidates'][0]['content']['parts'][-1]['text']
        w = lambda s: set(re.findall(r"[a-zà-ÿ0-9]+", s.lower()))
        extra, missing = w(heard) - w(L[k]), w(L[k]) - w(heard)
        ok = len(extra) <= 3 and len(missing) <= 3
        print(('OK  ' if ok else 'BAD ') + k, 'extra:', sorted(extra)[:8], 'missing:', sorted(missing)[:8], flush=True)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'plan'
    if cmd == 'plan':
        L = lines(); print(len(L), 'lines,', sum(map(len, L.values())), 'characters')
        for k, v in L.items(): print(f'{k}: {v[:90]}')
    elif cmd == 'json':   # the subtitles only
        json.dump(lines(), open(os.path.join(ROOT, 'content', 'voix.json'), 'w'), ensure_ascii=False, indent=1)
    elif cmd == 'speak':
        speak(sys.argv[2:])
    elif cmd == 'ask':
        ask()
    elif cmd == 'verify':
        verify(sys.argv[2:])
