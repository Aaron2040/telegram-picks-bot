"""Localized community access preview. No billing or membership changes."""
COPY = """es|Unirme a la comunidad|Método de pago|Vista previa. No se realizará ningún cobro.|Volver al video
en|Join the community|Payment method|Preview only. You will not be charged.|Back to video
pt|Aderir à comunidade|Método de pagamento|Pré-visualização. Não será feita nenhuma cobrança.|Voltar ao vídeo
pt-BR|Entrar na comunidade|Forma de pagamento|Prévia. Nenhum valor será cobrado.|Voltar ao vídeo
ar|الانضمام إلى المجتمع|طريقة الدفع|معاينة فقط. لن يتم خصم أي مبلغ.|العودة إلى الفيديو
cs|Připojit se ke komunitě|Způsob platby|Náhled. Nic vám nebude účtováno.|Zpět na video
zh|加入社区|支付方式|仅供预览，不会扣费。|返回视频
da|Bliv en del af fællesskabet|Betalingsmetode|Forhåndsvisning. Du bliver ikke opkrævet noget.|Tilbage til videoen
sk|Pridať sa ku komunite|Spôsob platby|Ukážka. Nebude vám účtovaný žiadny poplatok.|Späť na video
fil|Sumali sa komunidad|Paraan ng pagbabayad|Preview lamang. Walang sisingilin sa iyo.|Bumalik sa video
fr|Rejoindre la communauté|Mode de paiement|Aperçu. Aucun montant ne sera débité.|Retour à la vidéo
de|Der Community beitreten|Zahlungsmethode|Vorschau. Es wird nichts abgebucht.|Zurück zum Video
el|Συμμετοχή στην κοινότητα|Τρόπος πληρωμής|Προεπισκόπηση. Δεν θα χρεωθείτε.|Επιστροφή στο βίντεο
hi|समुदाय से जुड़ें|भुगतान का तरीका|यह केवल पूर्वावलोकन है। कोई शुल्क नहीं लगेगा।|वीडियो पर लौटें
it|Unisciti alla community|Metodo di pagamento|Anteprima. Non verrà addebitato alcun importo.|Torna al video
ja|コミュニティに参加|お支払い方法|プレビューです。料金は発生しません。|動画に戻る
ko|커뮤니티 가입|결제 수단|미리보기입니다. 요금이 청구되지 않습니다.|동영상으로 돌아가기
nl|Lid worden van de community|Betaalmethode|Voorbeeld. Er wordt niets afgeschreven.|Terug naar de video
pl|Dołącz do społeczności|Metoda płatności|Podgląd. Nie zostanie pobrana żadna opłata.|Wróć do filmu
ro|Alătură-te comunității|Metodă de plată|Previzualizare. Nu se va percepe nicio taxă.|Înapoi la videoclip
ru|Вступить в сообщество|Способ оплаты|Предпросмотр. Деньги не спишутся.|Вернуться к видео
sv|Gå med i gemenskapen|Betalningsmetod|Förhandsvisning. Inga pengar dras.|Tillbaka till videon
tr|Topluluğa katıl|Ödeme yöntemi|Önizleme. Ücret alınmayacak.|Videoya dön"""
COMMUNITY = {key:fields for key,*fields in (line.split("|") for line in COPY.splitlines())}

