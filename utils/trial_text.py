# Terms, confirmation, expiry label, exhausted, unavailable, test exception.
ROWS="""es|Al confirmar empiezan tus 7 días gratis para toda la comunidad. Solo una vez por cuenta. Salir y volver no reinicia el plazo. Al vencer se retira el acceso de prueba sin cargos.|Confirmar 7 días gratis|Acceso hasta|Ya usaste tus 7 días gratis. No puedes volver a canjearlos.|Acceso no disponible. Inténtalo de nuevo.|Cuenta de prueba. Puedes repetir el canje al vencer y volver a entrar durante los 7 días.
en|7 free days start when you confirm. Once per account. Rejoining does not restart the trial. Access ends automatically without charge.|Confirm 7 free days|Access until|You have already used your one-time trial.|Access unavailable. Try again.|Test account. You can rejoin and repeat after expiry.
pt|7 dias grátis a partir da confirmação. Uma vez por conta. Voltar a entrar não reinicia o prazo. O acesso termina sem cobrança.|Confirmar 7 dias grátis|Acesso até|Já utilizou a sua única oferta.|Acesso indisponível. Tente novamente.|Conta de teste. Pode voltar a entrar e repetir após o prazo.
pt-BR|7 dias grátis a partir da confirmação. Uma vez por conta. Sair e voltar não reinicia o prazo. O acesso termina sem cobrança.|Confirmar 7 dias grátis|Acesso até|Você já usou seu período gratuito único.|Acesso indisponível. Tente novamente.|Conta de teste. Pode voltar e repetir após o prazo.
ar|تبدأ ٧ أيام مجانية عند التأكيد، مرة واحدة لكل حساب. لا تتجدد المدة عند العودة. ينتهي الوصول دون رسوم.|تأكيد ٧ أيام مجانية|متاح حتى|سبق أن استخدمت التجربة الوحيدة.|غير متاح. حاول مجددًا.|حساب تجريبي. يمكنك العودة والتكرار بعد انتهاء المدة.
cs|7 dní zdarma od potvrzení. Jen jednou na účet. Návrat lhůtu neobnoví. Přístup skončí bez poplatku.|Potvrdit 7 dní zdarma|Přístup do|Zkušební doba již byla využita.|Nedostupné. Zkuste to znovu.|Testovací účet. Po vypršení lze opakovat.
zh|确认后免费使用7天。每个账号仅限一次，退出再加入不会重新计时。到期自动结束，不扣费。|确认免费试用7天|有效期至|您已使用过唯一一次试用机会。|暂时无法访问，请重试。|测试账号可重新加入，到期后可再次试用。
da|7 gratis dage fra bekræftelsen. Én gang pr. konto. Genindtræden nulstiller ikke perioden. Adgangen slutter uden betaling.|Bekræft 7 gratis dage|Adgang indtil|Prøveperioden er allerede brugt.|Ikke tilgængelig. Prøv igen.|Testkonto. Kan gentages efter udløb.
sk|7 dní zdarma od potvrdenia. Len raz na účet. Návrat lehotu neobnoví. Prístup skončí bez poplatku.|Potvrdiť 7 dní zdarma|Prístup do|Skúšobná doba už bola využitá.|Nedostupné. Skúste znova.|Testovací účet. Po uplynutí možno opakovať.
fil|7 libreng araw mula sa pagkumpirma. Isang beses bawat account. Hindi magsisimula ulit kapag bumalik. Matatapos nang walang singil.|Kumpirmahin ang 7 libreng araw|May access hanggang|Nagamit mo na ang libreng pagsubok.|Hindi magagamit. Subukang muli.|Test account. Puwedeng ulitin pagkatapos ng takdang oras.
fr|7 jours gratuits dès confirmation. Une fois par compte. Revenir ne relance pas la période. L’accès prend fin sans frais.|Confirmer les 7 jours gratuits|Accès jusqu’au|Votre essai unique a déjà été utilisé.|Accès indisponible. Réessayez.|Compte de test. Nouvel essai possible après expiration.
de|7 Tage gratis ab Bestätigung. Einmal pro Konto. Ein erneuter Beitritt startet die Frist nicht neu. Der Zugang endet kostenfrei.|7 kostenlose Tage bestätigen|Zugang bis|Die einmalige Testzeit wurde bereits genutzt.|Nicht verfügbar. Bitte erneut versuchen.|Testkonto. Nach Ablauf wiederholbar.
el|7 δωρεάν ημέρες από την επιβεβαίωση. Μία φορά ανά λογαριασμό. Η επιστροφή δεν ανανεώνει τη διάρκεια. Η πρόσβαση λήγει χωρίς χρέωση.|Επιβεβαίωση 7 δωρεάν ημερών|Πρόσβαση έως|Έχεις ήδη χρησιμοποιήσει τη δοκιμή.|Μη διαθέσιμο. Δοκίμασε ξανά.|Δοκιμαστικός λογαριασμός. Επανάληψη μετά τη λήξη.
hi|पुष्टि से 7 दिन मुफ़्त। हर खाते को एक बार। वापस आने पर अवधि फिर शुरू नहीं होगी। बिना शुल्क के पहुँच समाप्त होगी।|7 मुफ़्त दिनों की पुष्टि करें|इस समय तक पहुँच|आप अपना एकमात्र परीक्षण इस्तेमाल कर चुके हैं।|उपलब्ध नहीं। फिर कोशिश करें।|परीक्षण खाता। अवधि के बाद दोहरा सकते हैं।
it|7 giorni gratis dalla conferma. Una sola volta per account. Rientrare non azzera il periodo. L’accesso termina senza addebiti.|Conferma 7 giorni gratis|Accesso fino al|Hai già utilizzato la prova unica.|Accesso non disponibile. Riprova.|Account di prova. Ripetibile alla scadenza.
ja|確定から7日間無料。各アカウント1回限り。再参加しても期間は延長されません。終了時に課金されません。|7日間の無料体験を確定|利用期限|無料体験は利用済みです。|利用できません。再試行してください。|テスト用。期限後に再利用できます。
ko|확인 시 7일 무료 체험이 시작됩니다. 계정당 한 번이며 재가입해도 기간이 초기화되지 않습니다. 결제 없이 종료됩니다.|7일 무료 체험 확인|이용 기한|이미 무료 체험을 사용했습니다.|사용할 수 없습니다. 다시 시도하세요.|테스트 계정은 만료 후 재사용 가능합니다.
nl|7 dagen gratis vanaf bevestiging. Eén keer per account. Opnieuw deelnemen herstart de periode niet. De toegang eindigt zonder kosten.|Bevestig 7 gratis dagen|Toegang tot|Je hebt de proefperiode al gebruikt.|Niet beschikbaar. Probeer opnieuw.|Testaccount. Herhaalbaar na afloop.
pl|7 dni za darmo od potwierdzenia. Raz na konto. Powrót nie odnawia okresu. Dostęp wygasa bez opłat.|Potwierdź 7 darmowych dni|Dostęp do|Okres próbny został już wykorzystany.|Brak dostępu. Spróbuj ponownie.|Konto testowe. Można powtórzyć po wygaśnięciu.
ro|7 zile gratuite de la confirmare. O singură dată pe cont. Revenirea nu reîncepe perioada. Accesul expiră fără costuri.|Confirmă 7 zile gratuite|Acces până la|Ai folosit deja perioada de probă.|Acces indisponibil. Încearcă din nou.|Cont de test. Se poate repeta după expirare.
ru|7 бесплатных дней с момента подтверждения. Один раз на аккаунт. Повторный вход не продлевает срок. Доступ закончится без списаний.|Подтвердить 7 бесплатных дней|Доступ до|Пробный период уже использован.|Доступ временно закрыт. Повторите попытку.|Тестовый аккаунт. Можно повторить после окончания.
sv|7 gratis dagar från bekräftelsen. En gång per konto. Återinträde startar inte om perioden. Åtkomsten upphör utan avgift.|Bekräfta 7 gratis dagar|Tillgång till|Du har redan använt provperioden.|Inte tillgängligt. Försök igen.|Testkonto. Kan upprepas efter utgången.
tr|Onaydan itibaren 7 gün ücretsiz. Hesap başına bir kez. Tekrar katılmak süreyi sıfırlamaz. Erişim ücret alınmadan sona erer.|7 ücretsiz günü onayla|Erişim bitişi|Deneme hakkınızı zaten kullandınız.|Erişim yok. Tekrar deneyin.|Test hesabı. Süre bitince tekrarlanabilir."""
TRIAL = {k:v for k,*v in (row.split("|") for row in ROWS.splitlines())}


TRY = {
    "es":"Probar 7 días gratis", "en":"Try 7 days free", "pt":"Experimentar 7 dias grátis",
    "pt-BR":"Testar grátis por 7 dias", "ar":"جرّب ٧ أيام مجانًا", "cs":"Vyzkoušet 7 dní zdarma",
    "zh":"免费试用7天", "da":"Prøv gratis i 7 dage", "sk":"Vyskúšať 7 dní zdarma",
    "fil":"Subukan nang libre sa loob ng 7 araw", "fr":"Essayer 7 jours gratuitement",
    "de":"7 Tage kostenlos testen", "el":"Δωρεάν δοκιμή 7 ημερών", "hi":"7 दिन मुफ़्त आज़माएँ",
    "it":"Prova gratis per 7 giorni", "ja":"7日間無料で試す", "ko":"7일 무료 체험",
    "nl":"7 dagen gratis proberen", "pl":"Wypróbuj 7 dni za darmo", "ro":"Încearcă gratuit 7 zile",
    "ru":"Попробовать бесплатно 7 дней", "sv":"Prova gratis i 7 dagar", "tr":"7 gün ücretsiz dene",
}
