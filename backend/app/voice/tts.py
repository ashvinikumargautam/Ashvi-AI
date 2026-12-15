from gtts import gTTS


def synthesize(text: str, out_path: str = "reply.mp3", lang: str = "en") -> str:
    gTTS(text=text, lang=lang).save(out_path)
    return out_path
