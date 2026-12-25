import json
from .lucky import ROOT, VIDEOS, directory

NAMES = json.loads((ROOT/"data/lucky_names.json").read_text(encoding="utf8"))
# Residence, language, retry, official directory, budget, menu, other
_TEXT = """es|Selecciona tu país de residencia|Idioma del video|Reintentar|Registro oficial|Configurar banca|Menú|Otra región
en|Select your country of residence|Video language|Retry|Official register|Set budget|Menu|Other region
pt|Selecione o país de residência|Idioma do vídeo|Tentar novamente|Registo oficial|Definir orçamento|Menu|Outra região
pt-BR|Selecione seu país de residência|Idioma do vídeo|Tentar novamente|Registro oficial|Definir orçamento|Menu|Outra região
ar|اختر بلد إقامتك|لغة الفيديو|إعادة المحاولة|السجل الرسمي|تحديد الميزانية|القائمة|منطقة أخرى
cs|Vyberte zemi pobytu|Jazyk videa|Zkusit znovu|Oficiální registr|Nastavit rozpočet|Nabídka|Jiný region
zh|请选择您的居住国家或地区|视频语言|重试|官方名录|设置预算|菜单|其他地区
da|Vælg dit bopælsland|Videosprog|Prøv igen|Officielt register|Angiv budget|Menu|Anden region
sk|Vyberte krajinu pobytu|Jazyk videa|Skúsiť znova|Oficiálny register|Nastaviť rozpočet|Ponuka|Iný región
fil|Piliin ang bansang tinitirhan mo|Wika ng video|Subukang muli|Opisyal na talaan|Itakda ang badyet|Menu|Ibang rehiyon
fr|Sélectionnez votre pays de résidence|Langue de la vidéo|Réessayer|Registre officiel|Définir le budget|Menu|Autre région
de|Wähle dein Wohnsitzland|Videosprache|Erneut versuchen|Offizielles Register|Budget festlegen|Menü|Andere Region
el|Επίλεξε χώρα διαμονής|Γλώσσα βίντεο|Δοκιμή ξανά|Επίσημο μητρώο|Ορισμός προϋπολογισμού|Μενού|Άλλη περιοχή
hi|अपने निवास का देश चुनें|वीडियो की भाषा|फिर कोशिश करें|आधिकारिक सूची|बजट तय करें|मेन्यू|अन्य क्षेत्र
it|Seleziona il paese di residenza|Lingua del video|Riprova|Registro ufficiale|Imposta budget|Menu|Altra regione
ja|居住国を選択してください|動画の言語|再試行|公式登録簿|予算を設定|メニュー|その他の地域
ko|거주 국가를 선택하세요|동영상 언어|다시 시도|공식 목록|예산 설정|메뉴|기타 지역
nl|Selecteer je woonland|Videotaal|Opnieuw proberen|Officieel register|Budget instellen|Menu|Andere regio
pl|Wybierz kraj zamieszkania|Język filmu|Spróbuj ponownie|Oficjalny rejestr|Ustaw budżet|Menu|Inny region
ro|Alege țara de reședință|Limba videoclipului|Încearcă din nou|Registru oficial|Stabilește bugetul|Meniu|Altă regiune
ru|Выберите страну проживания|Язык видео|Повторить|Официальный реестр|Настроить бюджет|Меню|Другой регион
sv|Välj ditt bosättningsland|Videospråk|Försök igen|Officiellt register|Ange budget|Meny|Annan region
tr|İkamet ettiğiniz ülkeyi seçin|Video dili|Tekrar dene|Resmî kayıt|Bütçe belirle|Menü|Diğer bölge"""
TEXT = {k:fields for k,*fields in (row.split("|") for row in _TEXT.splitlines())}

def registry(region,key):
    for entry in directory(region):
        yield (TEXT[key][3]+" · "+entry["name"].split(" · ")[0],entry["url"])

