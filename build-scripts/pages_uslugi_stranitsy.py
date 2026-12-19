#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Страницы трёх услуг (19.12.2026, перестройка раздела по письму заказчицы):

- usluga-residencia — «Aufenthaltsgenehmigung und Cédula» (вобрала бывшие «Сопровождение и комплаенс»
  и RU «Инвесторский путь» — коротким абзацем);
- usluga-realestate — «Mieten und Kaufen von Immobilien» (добавлена аренда — как услуга, без цифр,
  сроков и цен);
- usluga-company — «Geschäftsgründung» (вобрала «Релокацию организаций» и покупку готового бизнеса).

Исходный язык — немецкий (утверждён по черновику vychitka/Grand-Paraguay_Neue-Struktur_DE_Entwurf_
2026-12-19.docx), RU/ES/EN — переводы без добавлений. Цены не называются: только «Erstanfrage
kostenfrei» со ссылкой на «Preise». Удалённые страницы услуг ведут 301-редиректом сюда (.htaccess).
"""
from build import page, breadcrumbs, schema_breadcrumb, href_to, NAV_LABELS
from charts import bar_chart

LANGS4 = ["ru", "es", "en", "de"]


def L(lang):
    return {pid: href_to(pid, lang) for pid in [
        "home", "uslugi", "protsess", "stoimost", "terminologiya", "kontakty", "paragvay-hub",
        "dok-temporal", "dok-permanente", "dok-investor", "dok-grazhdanstvo",
        "usluga-residencia", "usluga-realestate", "usluga-company",
    ]}


def crumbs(lang, page_id):
    """Хлебные крошки: Главная › Услуги › [текущая страница]."""
    l = L(lang)
    return breadcrumbs([
        (NAV_LABELS[lang]["home"], l["home"]),
        (NAV_LABELS[lang]["uslugi"], l["uslugi"]),
        (NAV_LABELS[lang][page_id], None),
    ])


def schema_crumbs(lang, page_id):
    l = L(lang)
    return schema_breadcrumb([
        (NAV_LABELS[lang]["home"], f"/{lang}/"),
        (NAV_LABELS[lang]["uslugi"], f"/{lang}/{l['uslugi']}"),
        (NAV_LABELS[lang][page_id], f"/{lang}/{l[page_id]}"),
    ])


def ul(items):
    return "<ul>\n" + "\n".join(f"      <li>{i}</li>" for i in items) + "\n    </ul>"


def _company_timing_svg(lang):
    """bar_chart сроков регистрации EAS / S.A. / S.R.L. Значения — рабочие дни, только для пропорции
    столбцов (EAS ≈72 рабочих часа ≈ 2 рабочих дня; S.A. и S.R.L. — середины диапазонов 8–30 и
    15–30 дней); подписи — диапазоны, не точная цифра."""
    disps = {
        "ru": ["≈72 раб. часа", "8–30 дней", "15–30 дней"],
        "es": ["≈72 h hábiles", "8–30 días", "15–30 días"],
        "en": ["≈72 business hrs", "8–30 days", "15–30 days"],
        "de": ["≈72 Arbeitsstd.", "8–30 Tage", "15–30 Tage"],
    }[lang]
    y_unit = {"ru": "дн.", "es": "días", "en": "days", "de": "Tage"}[lang]
    svg = bar_chart(["EAS", "S.A.", "S.R.L."], [2, 19, 22.5], disps, y_fmt=lambda v: f'{v:.0f} {y_unit}')
    return svg.replace('aria-label=""', f'aria-label="{COMPANY_CHART_CAPTION[lang]}"', 1)


COMPANY_CHART_CAPTION = {
    "ru": "Сроки регистрации: EAS — около 72 рабочих часов, S.A. — 8–30 рабочих дней, S.R.L. — 15–30 рабочих дней.",
    "es": "Plazos de inscripción: EAS, unas 72 horas hábiles; S.A., 8 a 30 días hábiles; S.R.L., 15 a 30 días hábiles.",
    "en": "Registration times: EAS — about 72 business hours, S.A. — 8 to 30 business days, S.R.L. — 15 to 30 business days.",
    "de": "Eintragungsfristen: EAS — etwa 72 Arbeitsstunden, S.A. — 8 bis 30 Werktage, S.R.L. — 15 bis 30 Werktage.",
}
_COMPANY_SVG = {lang: _company_timing_svg(lang) for lang in LANGS4}

# Общие для всех трёх страниц строки: «Erstanfrage kostenfrei …» со ссылкой на «Preise»
CTA_TAIL = {
    "de": 'Die Erstanfrage ist kostenfrei; jede weitere, eingehende Beratung erfolgt nach unseren <a href="{stoimost}">Tarifen</a>.',
    "ru": 'Первичное обращение бесплатно; все дальнейшие подробные консультации — по нашим <a href="{stoimost}">тарифам</a>.',
    "es": 'La primera consulta es sin costo; todo asesoramiento posterior y en profundidad se rige por nuestras <a href="{stoimost}">tarifas</a>.',
    "en": 'Your initial inquiry is free of charge; any further in-depth advice is provided according to our <a href="{stoimost}">rates</a>.',
}
CTA_BTN = {"de": "Beratung anfragen", "ru": "Оставить заявку на консультацию",
           "es": "Solicitar una consulta", "en": "Request a consultation"}
NOTE_AUTHORITIES = {
    "de": "Über Anträge entscheiden ausschließlich die zuständigen Behörden; ein bestimmtes Ergebnis oder eine bestimmte Frist können wir nicht zusichern.",
    "ru": "Решения по заявлениям принимают исключительно компетентные ведомства; мы не можем гарантировать определённый результат или срок.",
    "es": "Las decisiones sobre las solicitudes corresponden exclusivamente a las autoridades competentes; no podemos garantizar un resultado ni un plazo determinados.",
    "en": "Decisions on applications rest solely with the competent authorities; we cannot guarantee a particular outcome or timeframe.",
}


# ============================================================ 1. AUFENTHALT / ВНЖ

def residencia_body(lang, l):
    T = l["terminologiya"]
    rt = f'<a href="{T}#residencia-temporal">Residencia Temporal</a>'
    rp = f'<a href="{T}#residencia-permanente">Residencia Permanente</a>'
    ruc = f'<a href="{T}#ruc">RUC</a>'
    dnm = f'<a href="{T}#dnm">DNM</a>'
    mic = f'<a href="{T}#mic">MIC</a>'
    if lang == "de":
        return f'''
    <h2>Der Weg in zwei Etappen</h2>
    {ul([f"<strong>{rt}</strong> — die befristete Aufenthaltsgenehmigung, erteilt für bis zu zwei Jahre.",
         f"<strong>{rp}</strong> — die unbefristete Aufenthaltsgenehmigung, erteilt für zehn Jahre und verlängerbar; sie wird im Anschluss an die Temporal beantragt."])}
    <p>Mit der Aufenthaltsgenehmigung erhalten Sie die <a href="{T}#cedula">Cédula</a>. Sie weist Sie im Alltag aus und ist Voraussetzung für die paraguayische Steuernummer ({ruc}).</p>

    <h2>Unsere Leistung</h2>
    {ul([f"Erstgespräch und Einordnung in die passende Antragstellerkategorie — die Migrationsbehörde ({dnm}) unterscheidet seit Juli 2026 zwölf Kategorien (Resolution Nr. 407/2026).",
         f'Zusammenstellung und Prüfung Ihrer Unterlagen vor der Einreichung — Reisepass, Geburtsurkunde, Führungszeugnis und weitere Nachweise, einschließlich <a href="{T}#apostil">Apostille</a> und Übersetzung.',
         "Koordination der Termine bei den zuständigen Behörden und Begleitung zu allen Terminen, die Ihre persönliche Anwesenheit erfordern.",
         "Begleitung bis zur Cédula und später bei der Umwandlung in die Residencia Permanente."])}
    <p>Die vollständigen Checklisten finden Sie unter <a href="{l['dok-temporal']}">„Befristeter Aufenthalt: Dokumente“</a> und <a href="{l['dok-permanente']}">„Daueraufenthalt: Dokumente“</a>.</p>

    <h2>Nach Erhalt: den Status sichern</h2>
    <p>Mit der Residencia Temporal entsteht die Pflicht, eine Steuernummer ({ruc}) zu führen und regelmäßig Steuererklärungen abzugeben — auch Nullmeldungen, wenn keine Tätigkeit stattfindet. Versäumte Meldungen können die Umwandlung in die Residencia Permanente gefährden. Auf Wunsch übernehmen wir diese laufende Betreuung: RUC, Meldungen und Fristenkontrolle bis zur unbefristeten Aufenthaltsgenehmigung.</p>

    <h2>Investorenweg</h2>
    <p>Wer in Paraguay investiert, kann unter den Voraussetzungen der {mic}-Resolution Nr. 0283/2026 direkt die unbefristete Aufenthaltsgenehmigung beantragen, ohne vorherige Residencia Temporal. Voraussetzungen und Unterlagen: <a href="{l['dok-investor']}">„Investorenweg: Dokumente“</a>.</p>

    <h2>Weiterführend</h2>
    {ul([f'<a href="{l["dok-grazhdanstvo"]}">„Staatsbürgerschaft und Einbürgerung“</a> — der Schritt nach der Residencia Permanente',
         f'<a href="{l["protsess"]}">„Prozess und Fristen“</a> — der gesamte Ablauf im Überblick',
         f'<a href="{l["paragvay-hub"]}">„Paraguay: Wichtig zu wissen“</a> — alle Informationsseiten von A bis Z'])}
'''
    if lang == "ru":
        return f'''
    <h2>Путь в два этапа</h2>
    {ul([f"<strong>{rt}</strong> — временный вид на жительство (временная резиденция), выдаётся на срок до двух лет.",
         f"<strong>{rp}</strong> — постоянный вид на жительство (постоянная резиденция), выдаётся на десять лет с возможностью продления; оформляется после Temporal."])}
    <p>Вместе с видом на жительство вы получаете <a href="{T}#cedula">седулу</a>. Она удостоверяет вашу личность в повседневной жизни и нужна для получения парагвайского налогового номера ({ruc}).</p>

    <h2>Наша услуга</h2>
    {ul([f"Первичная консультация и определение подходящей категории заявителя — с июля 2026 года миграционная служба ({dnm}) различает двенадцать категорий (резолюция № 407/2026).",
         f'Сбор и проверка ваших документов до подачи — загранпаспорт, свидетельство о рождении, справка о несудимости и другие подтверждения, включая <a href="{T}#apostil">апостиль</a> и перевод.',
         "Согласование приёмов в компетентных ведомствах и сопровождение на всех встречах, где требуется ваше личное присутствие.",
         "Сопровождение до получения седулы, а затем — при переходе на Residencia Permanente."])}
    <p>Полные чек-листы — на страницах <a href="{l['dok-temporal']}">«Временная резидентура: документы»</a> и <a href="{l['dok-permanente']}">«Постоянная резидентура: документы»</a>.</p>

    <h2>После получения: сохранить статус</h2>
    <p>С получением Residencia Temporal возникает обязанность вести налоговый номер ({ruc}) и регулярно подавать налоговые декларации — в том числе нулевые, если деятельности не было. Пропущенная отчётность может поставить под угрозу переход на Residencia Permanente. По вашему желанию мы берём это сопровождение на себя: RUC, отчётность и контроль сроков вплоть до постоянного вида на жительство.</p>

    <h2>Инвесторский путь</h2>
    <p>Тот, кто инвестирует в Парагвай, может на условиях резолюции {mic} № 0283/2026 сразу подать на постоянный вид на жительство, без предварительной Residencia Temporal. Условия и документы — <a href="{l['dok-investor']}">«Инвесторский путь: документы»</a>.</p>

    <h2>Смотрите также</h2>
    {ul([f'<a href="{l["dok-grazhdanstvo"]}">«Гражданство и натурализация»</a> — шаг после Residencia Permanente',
         f'<a href="{l["protsess"]}">«Процесс и сроки»</a> — вся процедура в обзоре',
         f'<a href="{l["paragvay-hub"]}">«Парагвай: важно знать»</a> — все справочные страницы от А до Я'])}
'''
    if lang == "es":
        return f'''
    <h2>El camino en dos etapas</h2>
    {ul([f"<strong>{rt}</strong>: la residencia por tiempo limitado, otorgada por hasta dos años.",
         f"<strong>{rp}</strong>: la residencia por tiempo indefinido, otorgada por diez años y renovable; se solicita después de la Temporal."])}
    <p>Con la residencia recibe la <a href="{T}#cedula">cédula</a>. Lo identifica en la vida diaria y es requisito para obtener el número de contribuyente paraguayo ({ruc}).</p>

    <h2>Nuestro servicio</h2>
    {ul([f"Consulta inicial y encuadre en la categoría de solicitante adecuada: desde julio de 2026, la Dirección Nacional de Migraciones ({dnm}) distingue doce categorías (Resolución N.° 407/2026).",
         f'Reunión y revisión de sus documentos antes de presentarlos: pasaporte, partida de nacimiento, certificado de antecedentes y otros comprobantes, incluidas la <a href="{T}#apostil">apostilla</a> y la traducción.',
         "Coordinación de las citas ante las autoridades competentes y acompañamiento en todas las citas que requieren su presencia personal.",
         "Acompañamiento hasta la cédula y, más adelante, en la conversión a la Residencia Permanente."])}
    <p>Las listas completas están en <a href="{l['dok-temporal']}">«Residencia temporal: documentos»</a> y <a href="{l['dok-permanente']}">«Residencia permanente: documentos»</a>.</p>

    <h2>Después: mantener el estatus</h2>
    <p>Con la Residencia Temporal surge la obligación de tener un número de contribuyente ({ruc}) y presentar declaraciones tributarias de forma periódica, también en cero si no hay actividad. Las declaraciones omitidas pueden poner en riesgo la conversión a la Residencia Permanente. Si lo desea, nos encargamos de este acompañamiento continuo: RUC, declaraciones y control de plazos hasta la residencia permanente.</p>

    <h2>Vía de inversor</h2>
    <p>Quien invierte en Paraguay puede solicitar directamente la residencia permanente, sin Residencia Temporal previa, según las condiciones de la Resolución del {mic} N.° 0283/2026. Requisitos y documentos: <a href="{l['dok-investor']}">«Vía de inversor: documentos»</a>.</p>

    <h2>Más información</h2>
    {ul([f'<a href="{l["dok-grazhdanstvo"]}">«Ciudadanía y naturalización»</a>: el paso después de la Residencia Permanente',
         f'<a href="{l["protsess"]}">«Proceso y plazos»</a>: todo el procedimiento de un vistazo',
         f'<a href="{l["paragvay-hub"]}">«Paraguay: lo que conviene saber»</a>: todas las páginas informativas de la A a la Z'])}
'''
    return f'''
    <h2>Two stages</h2>
    {ul([f"<strong>{rt}</strong> — temporary residency, granted for up to two years.",
         f"<strong>{rp}</strong> — permanent residency, granted for ten years and renewable; you apply for it after the Temporal stage."])}
    <p>With your residency you receive the <a href="{T}#cedula">cédula</a>. It identifies you in everyday life and is required for a Paraguayan tax number ({ruc}).</p>

    <h2>Our service</h2>
    {ul([f"An initial consultation and placement in the right applicant category — since July 2026 the migration authority ({dnm}) has distinguished twelve categories (Resolution No. 407/2026).",
         f'Compiling and checking your documents before filing — passport, birth certificate, criminal record certificate and other evidence, including <a href="{T}#apostil">apostille</a> and translation.',
         "Coordinating appointments with the competent authorities and accompanying you to every appointment that requires you in person.",
         "Support through to the cédula and later in the conversion to Residencia Permanente."])}
    <p>The full checklists are on <a href="{l['dok-temporal']}">"Temporary Residency: Documents"</a> and <a href="{l['dok-permanente']}">"Permanent Residency: Documents"</a>.</p>

    <h2>After you receive it: keeping your status</h2>
    <p>With Residencia Temporal comes the obligation to hold a tax number ({ruc}) and file tax returns regularly — including nil returns when there is no activity. Missed filings can jeopardize the conversion to Residencia Permanente. On request, we take care of this ongoing support: RUC, filings and deadline tracking up to permanent residency.</p>

    <h2>Investor route</h2>
    <p>Those who invest in Paraguay can apply directly for permanent residency, without a prior Residencia Temporal, under the conditions of {mic} Resolution No. 0283/2026. Requirements and documents: <a href="{l['dok-investor']}">"Investor Route: Documents"</a>.</p>

    <h2>See also</h2>
    {ul([f'<a href="{l["dok-grazhdanstvo"]}">"Citizenship and Naturalization"</a> — the step after Residencia Permanente',
         f'<a href="{l["protsess"]}">"Process &amp; Timeline"</a> — the whole procedure at a glance',
         f'<a href="{l["paragvay-hub"]}">"Paraguay: Good to Know"</a> — all reference pages from A to Z'])}
'''


# ============================================================ 2. IMMOBILIEN

def realestate_body(lang, l):
    T = l["terminologiya"]
    indert = f'<a href="{T}#indert">INDERT</a>'
    esc = f'<a href="{T}#escribano">escribano</a>'
    if lang == "de":
        return f'''
    <h2>Mieten</h2>
    {ul(["Suche nach passenden Objekten gemeinsam mit Immobilienmaklern vor Ort — nach Ihren Vorgaben zu Lage, Größe und Budget.",
         "Begleitung zu Besichtigungen, auf Wunsch in Ihrer Landessprache.",
         "Prüfung des Mietvertrags vor der Unterschrift: Laufzeit, Kaution, Nebenkosten, Kündigung — verständlich erläutert.",
         "Begleitung bei Vertragsunterzeichnung und Übergabe."])}

    <h2>Kaufen</h2>
    {ul(["Prüfung der Eigentumskette: wer das Objekt vor dem Verkäufer besaß und auf welcher Grundlage.",
         f"Prüfung des Grundstücksstatus, insbesondere ob es sich um Land der Agrarreform handelt („lote agrario“, {indert}), das nicht frei an Ausländer verkauft werden darf.",
         f"Abschluss über einen unabhängigen Notar ({esc}), nicht über einen vom Verkäufer vorgeschlagenen.",
         "Vollmacht, falls Sie beim Abschluss nicht persönlich anwesend sein können."])}
    <p>Das Ergebnis ist ein Bericht zu Ihrem konkreten Objekt: ob es sich sicher erwerben lässt und worauf vor der Unterschrift zu achten ist.</p>

    <h2>Laufende und einmalige Kosten</h2>
    <p>Eigentümer zahlen jährlich die Grundsteuer (Impuesto Inmobiliario) in Höhe von 1 % des steuerlichen Werts. Beim Kauf fallen zusätzlich einmalige Kosten an — Notar, Registrierung und die kommunale Übertragungssteuer. Eine Übersicht finden Sie unter <a href="{l['stoimost']}">„Preise“</a>.</p>

    <h2>Region</h2>
    <p>Vor Ort sind wir in Encarnación und im Departamento Itapúa tätig. Objekte in anderen Landesteilen prüfen wir mit unseren Partnern aus der Ferne.</p>
'''
    if lang == "ru":
        return f'''
    <h2>Аренда</h2>
    {ul(["Поиск подходящих объектов вместе с риелторами на месте — по вашим требованиям к расположению, площади и бюджету.",
         "Сопровождение на просмотрах — по желанию на вашем родном языке.",
         "Проверка договора аренды до подписания: срок, залог, коммунальные платежи, расторжение — с понятными пояснениями.",
         "Сопровождение при подписании договора и передаче объекта."])}

    <h2>Покупка</h2>
    {ul(["Проверка цепочки прав собственности: кто владел объектом до продавца и на каком основании.",
         f"Проверка статуса участка — в частности, не относится ли он к землям аграрной реформы («lote agrario», {indert}), которые нельзя свободно продавать иностранцам.",
         f"Сделка через независимого нотариуса ({esc}), а не через предложенного продавцом.",
         "Доверенность, если вы не можете лично присутствовать при сделке."])}
    <p>Результат — отчёт по вашему конкретному объекту: можно ли безопасно его приобрести и на что обратить внимание до подписания.</p>

    <h2>Текущие и разовые расходы</h2>
    <p>Собственники ежегодно платят налог на недвижимость (Impuesto Inmobiliario) — 1 % от фискальной стоимости. При покупке добавляются разовые расходы — нотариус, регистрация и муниципальный налог на передачу права. Обзор — на странице <a href="{l['stoimost']}">«Стоимость»</a>.</p>

    <h2>Регион</h2>
    <p>На месте мы работаем в Энкарнасьоне и департаменте Итапуа. Объекты в других частях страны проверяем дистанционно вместе с нашими партнёрами.</p>
'''
    if lang == "es":
        return f'''
    <h2>Alquilar</h2>
    {ul(["Búsqueda de inmuebles adecuados junto con agentes inmobiliarios locales, según sus requisitos de ubicación, tamaño y presupuesto.",
         "Acompañamiento en las visitas, si lo desea en su propio idioma.",
         "Revisión del contrato de alquiler antes de la firma: plazo, garantía, gastos, rescisión, explicados con claridad.",
         "Acompañamiento en la firma del contrato y en la entrega."])}

    <h2>Comprar</h2>
    {ul(["Revisión de la cadena de títulos: quién fue propietario antes del vendedor y con qué fundamento.",
         f"Revisión del estatus del terreno, en particular si se trata de tierras de la reforma agraria («lote agrario», {indert}), que no pueden venderse libremente a extranjeros.",
         f"Firma ante un {esc} independiente, no ante uno propuesto por el vendedor.",
         "Poder, si no puede estar presente en la firma."])}
    <p>El resultado es un informe sobre su inmueble concreto: si puede adquirirse con seguridad y qué revisar antes de firmar.</p>

    <h2>Costos anuales y únicos</h2>
    <p>Los propietarios pagan cada año el Impuesto Inmobiliario, del 1 % del valor fiscal. En la compra se suman costos únicos: escribano, registro y el impuesto municipal a la transferencia. Un resumen está en <a href="{l['stoimost']}">«Costos»</a>.</p>

    <h2>Región</h2>
    <p>En el lugar trabajamos en Encarnación y el departamento de Itapúa. Los inmuebles en otras zonas del país los revisamos a distancia con nuestros socios.</p>
'''
    return f'''
    <h2>Renting</h2>
    {ul(["Searching for suitable properties with local real estate agents — based on your requirements for location, size and budget.",
         "Accompanying you to viewings, in your own language if you wish.",
         "Reviewing the lease before you sign: term, deposit, running costs, termination — clearly explained.",
         "Support at the signing and the handover."])}

    <h2>Buying</h2>
    {ul(["Checking the chain of title: who owned the property before the seller, and on what basis.",
         f'Checking the land\'s status, in particular whether it is agrarian reform land ("lote agrario", {indert}), which cannot be freely sold to foreigners.',
         f"Closing with an independent notary ({esc}), not one proposed by the seller.",
         "A power of attorney, if you cannot attend the closing in person."])}
    <p>The result is a report on your specific property: whether it can be acquired safely and what to look out for before signing.</p>

    <h2>Annual and one-off costs</h2>
    <p>Owners pay an annual property tax (Impuesto Inmobiliario) of 1% of the assessed value. A purchase also involves one-off costs — notary, registration and the municipal transfer tax. An overview is on the <a href="{l['stoimost']}">"Pricing"</a> page.</p>

    <h2>Region</h2>
    <p>On the ground, we work in Encarnación and the department of Itapúa. Properties in other parts of the country are checked remotely with our partners.</p>
'''


# ============================================================ 3. GESCHÄFTSGRÜNDUNG

def company_body(lang, l):
    T = l["terminologiya"]
    eas = f'<a href="{T}#eas">EAS</a>'
    sa = f'<a href="{T}#sa">S.A.</a>'
    srl = f'<a href="{T}#srl">S.R.L.</a>'
    suace = f'<a href="{T}#suace">SUACE</a>'
    ruc = f'<a href="{T}#ruc">RUC</a>'
    maq = f'<a href="{T}#maquila">Maquila</a>'
    ire = f'<a href="{T}#ire">IRE</a>'
    chart = f'''<div class="diagram">
      {_COMPANY_SVG[lang]}
    </div>'''
    if lang == "de":
        return f'''
    <h2>Die passende Rechtsform</h2>
    {ul([f"<strong>{eas}</strong> (vereinfachte Aktiengesellschaft) — die schnellste Form: Eintragung über {suace} in etwa 72 Arbeitsstunden bei Standardsatzung. Der gesetzliche Vertreter muss die paraguayische Staatsbürgerschaft oder eine Cédula besitzen; solange niemand im Unternehmen diese Voraussetzung erfüllt, kann ein Bevollmächtigter die Rolle übernehmen.",
         f"<strong>{sa}</strong> (Aktiengesellschaft) — Eintragung in 8 bis 30 Werktagen, ohne diese Anforderung an den Vertreter.",
         f"<strong>{srl}</strong> (Gesellschaft mit beschränkter Haftung) — Eintragung in 15 bis 30 Werktagen, ebenfalls ohne diese Anforderung."])}
    {chart}

    <h2>Unsere Leistung</h2>
    {ul(["Beratung zur Rechtsform, abgestimmt auf Ihr Vorhaben.",
         "Koordination der Eintragung — mit Ihrer persönlichen Anwesenheit in Paraguay.",
         f"Steuernummer ({ruc}) der Gesellschaft und, auf Wunsch, die laufenden Meldungen.",
         "Begleitung bei der Eröffnung des Firmenkontos."])}

    <h2>Bestehendes Unternehmen nach Paraguay verlegen</h2>
    <p>Verlegen Sie ein Unternehmen mitsamt Team, führen wir Gründung, <a href="{l['usluga-residencia']}">Aufenthaltsgenehmigungen</a> für Ihre Mitarbeiter und Firmenkonto als ein gemeinsames Projekt. Für Unternehmen, die für ausländische Auftraggeber produzieren oder Dienstleistungen exportieren, kommt das {maq}-Regime in Betracht (Gesetz Nr. 1064/97): eine einheitliche Steuer von 1 % anstelle der regulären 10 % Unternehmenssteuer ({ire}).</p>

    <h2>Laufendes Unternehmen erwerben</h2>
    <p>Statt neu zu gründen, können Sie auch ein bestehendes Unternehmen übernehmen. Wir begleiten den Erwerb: unabhängige Bewertung anhand der tatsächlichen Kennzahlen, Prüfung von Unterlagen und Verbindlichkeiten, Begleitung der Übergabe.</p>
'''
    if lang == "ru":
        return f'''
    <h2>Подходящая правовая форма</h2>
    {ul([f"<strong>{eas}</strong> (упрощённое акционерное общество) — самая быстрая форма: регистрация через {suace} примерно за 72 рабочих часа по типовому уставу. Законный представитель должен иметь парагвайское гражданство или седулу; пока в компании нет человека, отвечающего этому условию, эту роль может выполнять представитель по доверенности.",
         f"<strong>{sa}</strong> (акционерное общество) — регистрация за 8–30 рабочих дней, без этого требования к представителю.",
         f"<strong>{srl}</strong> (общество с ограниченной ответственностью) — регистрация за 15–30 рабочих дней, также без этого требования."])}
    {chart}

    <h2>Наша услуга</h2>
    {ul(["Консультация по правовой форме с учётом ваших планов.",
         "Координация регистрации — при вашем личном присутствии в Парагвае.",
         f"Налоговый номер ({ruc}) компании и, по желанию, текущая отчётность.",
         "Сопровождение при открытии корпоративного счёта."])}

    <h2>Перенос действующей компании в Парагвай</h2>
    <p>Если вы переносите компанию вместе с командой, мы ведём регистрацию, <a href="{l['usluga-residencia']}">виды на жительство</a> для сотрудников и корпоративный счёт как единый проект. Для компаний, которые производят для иностранных заказчиков или экспортируют услуги, может подойти режим {maq} (закон № 1064/97): единый налог 1 % вместо стандартных 10 % налога на прибыль ({ire}).</p>

    <h2>Покупка действующего бизнеса</h2>
    <p>Вместо регистрации с нуля можно приобрести существующую компанию. Мы сопровождаем покупку: независимая оценка по фактическим показателям, проверка документов и обязательств, сопровождение передачи.</p>
'''
    if lang == "es":
        return f'''
    <h2>La forma jurídica adecuada</h2>
    {ul([f"<strong>{eas}</strong> (Empresa por Acciones Simplificada): la forma más rápida, con inscripción a través de {suace} en unas 72 horas hábiles con estatuto tipo. El representante legal debe tener ciudadanía paraguaya o cédula; mientras nadie en la empresa cumpla ese requisito, un apoderado puede asumir esa función.",
         f"<strong>{sa}</strong> (Sociedad Anónima): inscripción en 8 a 30 días hábiles, sin ese requisito para el representante.",
         f"<strong>{srl}</strong> (Sociedad de Responsabilidad Limitada): inscripción en 15 a 30 días hábiles, también sin ese requisito."])}
    {chart}

    <h2>Nuestro servicio</h2>
    {ul(["Asesoramiento sobre la forma jurídica, según su proyecto.",
         "Coordinación de la inscripción, con su presencia personal en Paraguay.",
         f"Número de contribuyente ({ruc}) de la sociedad y, si lo desea, las declaraciones periódicas.",
         "Acompañamiento en la apertura de la cuenta empresarial."])}

    <h2>Trasladar una empresa existente a Paraguay</h2>
    <p>Si traslada una empresa junto con su equipo, gestionamos la constitución, las <a href="{l['usluga-residencia']}">residencias</a> de sus colaboradores y la cuenta empresarial como un único proyecto. Para empresas que producen para clientes extranjeros o exportan servicios puede ser adecuado el régimen de {maq} (Ley N.° 1064/97): un impuesto único del 1 % en lugar del 10 % habitual del impuesto a la renta empresarial ({ire}).</p>

    <h2>Comprar un negocio en marcha</h2>
    <p>En lugar de constituir una empresa nueva, también puede adquirir una existente. Acompañamos la compra: valuación independiente según los indicadores reales, revisión de documentos y obligaciones, acompañamiento en la transferencia.</p>
'''
    return f'''
    <h2>The right legal form</h2>
    {ul([f"<strong>{eas}</strong> (simplified joint-stock company) — the fastest form: registration through {suace} in about 72 business hours with a standard charter. The legal representative must hold Paraguayan citizenship or a cédula; until someone in the company meets this requirement, a proxy can take on the role.",
         f"<strong>{sa}</strong> (joint-stock company) — registration in 8 to 30 business days, without this requirement for the representative.",
         f"<strong>{srl}</strong> (limited liability company) — registration in 15 to 30 business days, also without this requirement."])}
    {chart}

    <h2>Our service</h2>
    {ul(["Advice on the legal form, tailored to your plans.",
         "Coordinating the registration — with you present in Paraguay.",
         f"The company's tax number ({ruc}) and, on request, the ongoing filings.",
         "Support in opening the business account."])}

    <h2>Relocating an existing company to Paraguay</h2>
    <p>If you relocate a company together with its team, we handle the incorporation, <a href="{l['usluga-residencia']}">residency</a> for your employees and the business account as one project. For companies that manufacture for foreign clients or export services, the {maq} regime (Law No. 1064/97) may be an option: a single tax of 1% instead of the standard 10% corporate income tax ({ire}).</p>

    <h2>Acquiring a running business</h2>
    <p>Instead of starting from scratch, you can also take over an existing company. We support the acquisition: independent valuation based on actual figures, review of documents and liabilities, support through the handover.</p>
'''


PAGES = {
"usluga-residencia": dict(
    body=residencia_body,
    de=dict(title="Aufenthaltsgenehmigung und Cédula in Paraguay | Grand Paraguay",
            description="Befristete und unbefristete Aufenthaltsgenehmigung in Paraguay und die Cédula: Vorbereitung und Prüfung der Unterlagen, Begleitung bei den Behörden, Erhalt des Status.",
            lead="Die Aufenthaltsgenehmigung erlaubt Ihnen, in Paraguay zu leben und zu arbeiten; die Cédula de Identidad ist das zugehörige paraguayische Ausweisdokument. Wir begleiten Sie durch das gesamte Verfahren — von den ersten Unterlagen bis zur Cédula in Ihren Händen.",
            final_h2="Sprechen Sie uns an",
            final_p="Wir klären Ihre Antragstellerkategorie und die nötigen Unterlagen.",
            note=NOTE_AUTHORITIES["de"]),
    ru=dict(title="ВНЖ и седула в Парагвае | Grand Paraguay",
            description="Временный и постоянный вид на жительство в Парагвае и седула: подготовка и проверка документов, сопровождение в ведомствах, получение статуса.",
            lead="Вид на жительство (резиденция) даёт право жить и работать в Парагвае; Cédula de Identidad — соответствующее парагвайское удостоверение личности. Мы сопровождаем вас на протяжении всей процедуры — от первых документов до седулы у вас в руках.",
            final_h2="Свяжитесь с нами",
            final_p="Определим вашу категорию заявителя и нужные документы.",
            note=NOTE_AUTHORITIES["ru"]),
    es=dict(title="Residencia y cédula en Paraguay | Grand Paraguay",
            description="Residencia temporal y permanente en Paraguay y la cédula: preparación y revisión de documentos, acompañamiento ante las autoridades, obtención del estatus.",
            lead="La residencia le permite vivir y trabajar en Paraguay; la Cédula de Identidad es el documento de identidad paraguayo correspondiente. Lo acompañamos durante todo el trámite, desde los primeros documentos hasta tener la cédula en sus manos.",
            final_h2="Contáctenos",
            final_p="Aclaramos su categoría de solicitante y los documentos necesarios.",
            note=NOTE_AUTHORITIES["es"]),
    en=dict(title="Residency and Cédula in Paraguay | Grand Paraguay",
            description="Temporary and permanent residency in Paraguay and the cédula: preparing and checking documents, support with the authorities, obtaining your status.",
            lead="Residency allows you to live and work in Paraguay; the Cédula de Identidad is the corresponding Paraguayan identity document. We guide you through the entire procedure — from the first documents to the cédula in your hands.",
            final_h2="Get in touch",
            final_p="We clarify your applicant category and the documents you need.",
            note=NOTE_AUTHORITIES["en"]),
),
"usluga-realestate": dict(
    body=realestate_body,
    de=dict(title="Mieten und Kaufen von Immobilien in Paraguay | Grand Paraguay",
            description="Immobilie in Paraguay mieten oder kaufen: Suche, Prüfung von Vertrag und Eigentumsverhältnissen, Abschluss über einen unabhängigen Notar — in Encarnación und Itapúa.",
            lead="Ein passendes Zuhause ist die Grundlage für Ihren Neuanfang. Wir begleiten Sie bei Miete und Kauf — von der Suche über die Prüfung bis zum Abschluss — gemeinsam mit Immobilienmaklern und unabhängigen Notaren vor Ort.",
            final_h2="Haben Sie ein Objekt im Blick oder suchen Sie noch?",
            final_p="",
            note="Die Prüfung verringert die Risiken eines Geschäfts; die Entscheidung über Miete oder Kauf treffen Sie."),
    ru=dict(title="Аренда и покупка недвижимости в Парагвае | Grand Paraguay",
            description="Арендовать или купить недвижимость в Парагвае: поиск, проверка договора и права собственности, сделка через независимого нотариуса — в Энкарнасьоне и Итапуа.",
            lead="Подходящее жильё — основа новой жизни. Мы сопровождаем вас при аренде и покупке — от поиска через проверку до заключения сделки — вместе с риелторами и независимыми нотариусами на месте.",
            final_h2="Присмотрели объект или ещё ищете?",
            final_p="",
            note="Проверка снижает риски сделки; решение об аренде или покупке принимаете вы."),
    es=dict(title="Alquiler y compra de inmuebles en Paraguay | Grand Paraguay",
            description="Alquilar o comprar un inmueble en Paraguay: búsqueda, revisión del contrato y de la titularidad, firma ante un escribano independiente, en Encarnación e Itapúa.",
            lead="Una vivienda adecuada es la base de su nuevo comienzo. Lo acompañamos en el alquiler y la compra, desde la búsqueda y la revisión hasta la firma, junto con agentes inmobiliarios y escribanos independientes en el lugar.",
            final_h2="¿Tiene un inmueble en vista o sigue buscando?",
            final_p="",
            note="La revisión reduce los riesgos de la operación; la decisión de alquilar o comprar es suya."),
    en=dict(title="Renting and Buying Property in Paraguay | Grand Paraguay",
            description="Renting or buying property in Paraguay: search, review of the contract and title, closing with an independent notary — in Encarnación and Itapúa.",
            lead="The right home is the foundation of your new beginning. We support you in renting and buying — from the search through the review to the closing — together with local real estate agents and independent notaries.",
            final_h2="Have a property in mind, or still searching?",
            final_p="",
            note="The review reduces the risks of a transaction; the decision to rent or buy is yours."),
),
"usluga-company": dict(
    body=company_body,
    de=dict(title="Geschäftsgründung in Paraguay: EAS, S.A., S.R.L. | Grand Paraguay",
            description="Unternehmen in Paraguay gründen: Wahl der Rechtsform EAS, S.A. oder S.R.L., Eintragung, RUC und Firmenkonto — auch Verlegung eines Unternehmens und Erwerb eines laufenden Betriebs.",
            lead="Mit einer eigenen Gesellschaft stellen Sie in Paraguay Rechnungen, beschäftigen Mitarbeiter und führen ein Firmenkonto. Wir begleiten Sie von der Wahl der Rechtsform bis zum Start der Geschäftstätigkeit; die Eintragung übernimmt ein geprüfter Partner vor Ort.",
            final_h2="Sprechen Sie uns an",
            final_p="Wir klären mit Ihnen die passende Rechtsform und die nächsten Schritte.",
            note="Über Eintragung und Fristen entscheiden die zuständigen Behörden."),
    ru=dict(title="Открытие бизнеса в Парагвае: EAS, S.A., S.R.L. | Grand Paraguay",
            description="Открыть компанию в Парагвае: выбор правовой формы EAS, S.A. или S.R.L., регистрация, RUC и корпоративный счёт — а также перенос компании и покупка действующего бизнеса.",
            lead="Собственная компания позволяет выставлять счета в Парагвае, нанимать сотрудников и вести корпоративный счёт. Мы сопровождаем вас от выбора правовой формы до начала деятельности; регистрацию проводит проверенный партнёр на месте.",
            final_h2="Свяжитесь с нами",
            final_p="Вместе определим подходящую правовую форму и следующие шаги.",
            note="Решения о регистрации и её сроки определяют компетентные ведомства."),
    es=dict(title="Constitución de empresas en Paraguay: EAS, S.A., S.R.L. | Grand Paraguay",
            description="Crear una empresa en Paraguay: elección de la forma jurídica EAS, S.A. o S.R.L., inscripción, RUC y cuenta empresarial; también traslado de empresas y compra de un negocio en marcha.",
            lead="Con una sociedad propia puede facturar en Paraguay, contratar personal y tener una cuenta empresarial. Lo acompañamos desde la elección de la forma jurídica hasta el inicio de la actividad; la inscripción la realiza un socio verificado en el lugar.",
            final_h2="Contáctenos",
            final_p="Definimos con usted la forma jurídica adecuada y los próximos pasos.",
            note="La inscripción y sus plazos dependen de las autoridades competentes."),
    en=dict(title="Setting Up a Business in Paraguay: EAS, S.A., S.R.L. | Grand Paraguay",
            description="Setting up a company in Paraguay: choosing the legal form (EAS, S.A. or S.R.L.), registration, RUC and business account — plus relocating a company and acquiring a running business.",
            lead="With your own company you can issue invoices in Paraguay, employ staff and hold a business account. We guide you from choosing the legal form to starting operations; registration is handled by a vetted local partner.",
            final_h2="Get in touch",
            final_p="Together we determine the right legal form and the next steps.",
            note="Registration and its timing are decided by the competent authorities."),
),
}


for page_id, spec in PAGES.items():
    for lang in LANGS4:
        t = spec[lang]
        l = L(lang)
        final_p = (t["final_p"] + " " if t["final_p"] else "") + CTA_TAIL[lang].format(**l)
        body = f'''
{crumbs(lang, page_id)}
<section class="hero" style="padding-top:24px;">
  <div class="wrap"><h1>{NAV_LABELS[lang][page_id]}</h1>
  <p class="lead">{t["lead"]}</p>
  </div>
</section>
<section style="padding-top:0;">
  <div class="prose">
    {spec["body"](lang, l)}
    <p class="service-note">{t["note"]}</p>
  </div>
</section>
<div class="prose">
  <div class="final-cta">
    <h2>{t["final_h2"]}</h2>
    <p>{final_p}</p>
    <a class="btn" href="{l['kontakty']}">{CTA_BTN[lang]}</a>
  </div>
</div>
'''
        schema = {"@context": "https://schema.org", "@type": "Service", "name": NAV_LABELS[lang][page_id],
                  "description": t["description"],
                  "provider": {"@type": "Organization", "name": "Fortuna Vida E.A.S."}, "areaServed": "Paraguay"}
        page(page_id, lang, t["title"], t["description"], body,
             extra_schema=[schema_crumbs(lang, page_id), schema])
