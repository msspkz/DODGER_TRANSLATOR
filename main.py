from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel
import argostranslate.package
import argostranslate.translate
import os
from dotenv import load_dotenv
load_dotenv()
app = FastAPI(title="Translation API", version="1.0", docs_url=None, redoc_url=None, openapi_url=None)

# ----------------------
# Конфиг: ключ API
# ----------------------
API_KEY = os.getenv("TRANSLATION_API_KEY", "my-secret-key")  # можно задать через env

# ----------------------
# Класс перевода
# ----------------------
class TranslateService:
    def __init__(self, from_code='en', to_code='ru'):
        self.from_code = from_code
        self.to_code = to_code
        self._ensure_model_installed()

    def _ensure_model_installed(self):
        installed_languages = argostranslate.translate.get_installed_languages()
        from_lang = next((lang for lang in installed_languages if lang.code == self.from_code), None)
        to_lang = next((lang for lang in installed_languages if lang.code == self.to_code), None)

        if from_lang and to_lang and from_lang.get_translation(to_lang):
            return

        argostranslate.package.update_package_index()
        available_packages = argostranslate.package.get_available_packages()
        package = next(
            (pkg for pkg in available_packages if pkg.from_code == self.from_code and pkg.to_code == self.to_code),
            None
        )

        if not package:
            raise Exception(f"No model found for {self.from_code} → {self.to_code}")

        path = package.download()
        argostranslate.package.install_from_path(path)

    def translate(self, text: str) -> str:
        from_lang = next(lang for lang in argostranslate.translate.get_installed_languages() if lang.code == self.from_code)
        to_lang = next(lang for lang in argostranslate.translate.get_installed_languages() if lang.code == self.to_code)
        translation = from_lang.get_translation(to_lang)
        return translation.translate(text)

translator = TranslateService(from_code="en", to_code="ru")

# ----------------------
# FastAPI модели
# ----------------------
class TranslationRequest(BaseModel):
    text: str

class TranslationResponse(BaseModel):
    translated_text: str

# ----------------------
# Эндпоинт с проверкой API ключа
# ----------------------
@app.post("/translate", response_model=TranslationResponse)
def translate_text(request: TranslationRequest, x_api_key: str = Header(...)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")
    try:
        translated = translator.translate(request.text)
        return TranslationResponse(translated_text=translated)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
