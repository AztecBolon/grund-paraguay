#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Главная и Услуги — ru/es/en"""
from build import page, breadcrumbs, schema_breadcrumb, ORG_SCHEMA, ICONS, DOMAIN, href_to, NAV_LABELS, chart_slider, seal_svg, hero_photo_slider, SERVICE_ORDER, ALLTAG_ANCHOR
from chart_data import build_topics, render_topic, UI_LABELS

def L(lang):
    return {pid: href_to(pid, lang) for pid in
            ["home","uslugi","protsess","riski","stoimost","o-kompanii","konfidentsialnost","keisy","kontakty","terminologiya","kak-my-rabotaem",
             "usluga-residencia","usluga-realestate","usluga-company"]}

# =========================================================== ГЛАВНАЯ / HOME

# 19.12.2026 — Главная перестроена по письму заказчицы: позиционирование «юридическое сопровождение»
# заменено на «сервисная компания — связующее звено»; DE — утверждённый текст, RU/ES/EN — переводы.
# Ссылка на «Тарифы» в final_p — плейсхолдер {stoimost}.
HOME = {
"ru": dict(
    title="Ваш старт в Парагвае: седула, недвижимость, открытие бизнеса | Grand Paraguay",
    description="Grand Paraguay сопровождает ваш переезд в Парагвай: седула и вид на жительство, аренда и покупка недвижимости, открытие бизнеса. Первичное обращение — бесплатно.",
    kicker="Grand Paraguay — ваш партнёр для старта в Парагвае",
    h1="Новая жизнь в Парагвае — надёжно и просто",
    lead="Мы лично сопровождаем вас на пути в Парагвай: от седулы и подходящего жилья до собственной компании — с серьёзной командой в Энкарнасьоне и надёжными партнёрами на месте.",
    cta1="Оставить заявку на консультацию", cta2="Смотреть услуги",
    services_h2="Услуги",
    svc_desc={"usluga-residencia": "От первого документа до седулы: тщательная подготовка и личное сопровождение.",
              "usluga-realestate": "Поиск, проверка договора и права собственности, сопровождение до заключения сделки.",
              "usluga-company": "Подходящая правовая форма, регистрация и первые шаги вашей компании."},
    more="Подробнее →",
    final_h2="Свяжитесь с нами",
    final_p='Первичное обращение бесплатно; все дальнейшие подробные консультации — по нашим <a href="{stoimost}">тарифам</a>.',
    final_cta="Оставить заявку на консультацию",
),
"es": dict(
    title="Su comienzo en Paraguay: cédula, inmuebles, constitución de empresas | Grand Paraguay",
    description="Grand Paraguay acompaña su nuevo comienzo en Paraguay: cédula y residencia, alquiler y compra de inmuebles, constitución de empresas. Primera consulta sin costo.",
    kicker="Grand Paraguay — su aliado para comenzar en Paraguay",
    h1="Su nuevo comienzo en Paraguay, seguro y sencillo",
    lead="Lo acompañamos personalmente en su camino a Paraguay: desde la cédula y la vivienda adecuada hasta su propia empresa, con un equipo serio en Encarnación y socios de confianza en el lugar.",
    cta1="Solicitar una consulta", cta2="Ver servicios",
    services_h2="Servicios",
    svc_desc={"usluga-residencia": "Desde el primer documento hasta la cédula: preparación cuidadosa y acompañamiento personal.",
              "usluga-realestate": "Búsqueda, revisión del contrato y de la propiedad, acompañamiento hasta la firma.",
              "usluga-company": "La forma jurídica adecuada, la inscripción y los primeros pasos de su empresa."},
    more="Más información →",
    final_h2="Contáctenos",
    final_p='La primera consulta es sin costo; todo asesoramiento posterior y en profundidad se rige por nuestras <a href="{stoimost}">tarifas</a>.',
    final_cta="Solicitar una consulta",
),
"en": dict(
    title="Your Start in Paraguay: Cédula, Property, Business Setup | Grand Paraguay",
    description="Grand Paraguay supports your fresh start in Paraguay: cédula and residency, renting and buying property, setting up a business. Your initial inquiry is free of charge.",
    kicker="Grand Paraguay — your partner for a start in Paraguay",
    h1="Your new beginning in Paraguay — safe and simple",
    lead="We personally guide you on your way to Paraguay: from the cédula and the right home to your own company — with a professional team in Encarnación and reliable partners on the ground.",
    cta1="Request a consultation", cta2="See our services",
    services_h2="Services",
    svc_desc={"usluga-residencia": "From the first document to your cédula: carefully prepared and personally guided.",
              "usluga-realestate": "Search, review of the contract and ownership, support through to signing.",
              "usluga-company": "The right legal form, registration and your company's first steps."},
    more="Learn more →",
    final_h2="Get in touch",
    final_p='Your initial inquiry is free of charge; any further in-depth advice is provided according to our <a href="{stoimost}">rates</a>.',
    final_cta="Request a consultation",
),
"de": dict(
    title="Ihr Start in Paraguay: Cédula, Immobilien, Geschäftsgründung | Grand Paraguay",
    description="Grand Paraguay begleitet Ihren Neuanfang in Paraguay: Cédula und Aufenthaltsgenehmigung, Mieten und Kaufen von Immobilien, Geschäftsgründung. Erstanfrage kostenfrei.",
    kicker="Grand Paraguay — Ihr Partner für den Start in Paraguay",
    h1="Ihr Neuanfang in Paraguay — sicher und einfach",
    lead="Wir begleiten Sie persönlich auf dem Weg nach Paraguay: von der Cédula über das passende Zuhause bis zum eigenen Unternehmen — mit einem seriösen Team in Encarnación und verlässlichen Partnern vor Ort.",
    cta1="Beratung anfragen", cta2="Leistungen ansehen",
    services_h2="Leistungen",
    svc_desc={"usluga-residencia": "Von der ersten Unterlage bis zur Cédula: sorgfältig vorbereitet und persönlich begleitet.",
              "usluga-realestate": "Suche, Prüfung von Vertrag und Eigentum, Begleitung bis zum Abschluss.",
              "usluga-company": "Die passende Rechtsform, die Eintragung und die ersten Schritte Ihres Unternehmens."},
    more="Mehr erfahren →",
    final_h2="Sprechen Sie uns an",
    final_p='Die Erstanfrage ist kostenfrei; jede weitere, eingehende Beratung erfolgt nach unseren <a href="{stoimost}">Tarifen</a>.',
    final_cta="Beratung anfragen",
),
}

# 19.12.2026 — блок «Herzlich willkommen!» (текст заказчицы, правки только по орфографии/грамматике —
# согласованы в черновике vychitka/Grand-Paraguay_Neue-Struktur_DE_Entwurf_2026-12-19.docx).
# Абзац more_p скрыт под «mehr lesen …» — <details>, раскрытие на месте, без JS.
WELCOME = {
"de": dict(
    h2="Herzlich willkommen!",
    p1="Mit all unserer persönlichen Erfahrung unterstützen wir Sie mit einem exzellenten, seriösen Team, um Ihren Start in ein Leben in Paraguay sicher und einfach zu gestalten.",
    list_intro="Unser Service umfasst:",
    items=["die Cédula, das paraguayische Ausweisdokument, mit der damit einhergehenden Aufenthaltsgenehmigung",
           "Mieten und Kaufen von Immobilien", "Geschäftsgründung"],
    p2="Um das Paket abzurunden, können Sie bei uns auch eine Begleitung für Ihren Neuanfang im Alltag in Encarnación buchen — zum Beispiel für Schul- oder Arzttermine in Ihrer Landessprache.",
    p3="Weitere Wünsche? Lassen Sie es uns wissen …",
    p4='Denn grundsätzlich lautet unser Motto: „Geht nicht, gibt’s nicht!“ Wir finden die passende Umsetzung für Ihre Träume. Sprechen Sie uns an. Die Erstanfrage ist kostenfrei; weitere, eingehende Beratung erfolgt nach unseren <a href="{stoimost}">Tarifen</a>.',
    more="mehr lesen …",
    more_p="Wir sind ein Dienstleistungsunternehmen und fungieren als Bindeglied zwischen Ihnen und den Ansprechpartnern, die für einen reibungslosen Ablauf nötig sind — etwa Behörden, Notaren, Rechtsanwälten und Immobilienmaklern. Wir haben den Prozess selbst durchlaufen; aus dieser eigenen Erfahrung sind unsere zuverlässigen Kontakte hervorgegangen. So unterstützen wir Sie mit einem guten Gefühl, mit Informationen aus erster Hand und mit einer soliden Grundlage für Ihren Lebensschritt nach Paraguay.",
),
"ru": dict(
    h2="Добро пожаловать!",
    p1="Опираясь на весь наш личный опыт и на превосходную, серьёзную команду, мы поможем вам сделать старт новой жизни в Парагвае надёжным и простым.",
    list_intro="Наши услуги:",
    items=["седула — парагвайское удостоверение личности — и связанный с ней вид на жительство",
           "аренда и покупка недвижимости", "открытие бизнеса"],
    p2="Чтобы пакет был полным, вы можете заказать у нас и сопровождение для нового начала в повседневной жизни в Энкарнасьоне — например, в школу или к врачу, на вашем родном языке.",
    p3="Есть другие пожелания? Сообщите нам…",
    p4='Ведь наш главный девиз: «Нет ничего невозможного!» Мы найдём подходящее воплощение для вашей мечты. Обращайтесь к нам. Первичное обращение бесплатно; дальнейшие подробные консультации — по нашим <a href="{stoimost}">тарифам</a>.',
    more="читать дальше…",
    more_p="Мы — сервисная компания и выступаем связующим звеном между вами и теми, кто необходим, чтобы всё прошло гладко, — ведомствами, нотариусами, адвокатами и риелторами. Мы сами прошли этот путь; из этого собственного опыта и выросли наши надёжные контакты. Поэтому мы поддерживаем вас с уверенностью, с информацией из первых рук и с прочной основой для вашего жизненного шага в Парагвай.",
),
"es": dict(
    h2="¡Bienvenidos!",
    p1="Con toda nuestra experiencia personal y un equipo excelente y serio, lo acompañamos para que su comienzo de una vida en Paraguay sea seguro y sencillo.",
    list_intro="Nuestro servicio incluye:",
    items=["la cédula, el documento de identidad paraguayo, junto con la residencia correspondiente",
           "alquiler y compra de inmuebles", "constitución de empresas"],
    p2="Para completar el paquete, también puede contratar con nosotros un acompañamiento para su nuevo comienzo en la vida diaria en Encarnación, por ejemplo para citas en la escuela o con el médico, en su propio idioma.",
    p3="¿Tiene otros deseos? Háganoslo saber…",
    p4='Porque nuestro lema es: «¡No hay nada imposible!» Encontramos la forma adecuada de hacer realidad sus sueños. Contáctenos. La primera consulta es sin costo; el asesoramiento posterior y en profundidad se rige por nuestras <a href="{stoimost}">tarifas</a>.',
    more="leer más…",
    more_p="Somos una empresa de servicios y actuamos como nexo entre usted y los interlocutores necesarios para un proceso sin contratiempos, como autoridades, escribanos, abogados y agentes inmobiliarios. Hemos recorrido este proceso nosotros mismos; de esa experiencia propia surgieron nuestros contactos de confianza. Así lo acompañamos con tranquilidad, con información de primera mano y con una base sólida para su paso vital hacia Paraguay.",
),
"en": dict(
    h2="Welcome!",
    p1="Drawing on all our personal experience and an excellent, professional team, we help make your start to a new life in Paraguay safe and simple.",
    list_intro="Our services include:",
    items=["the cédula, Paraguay's identity document, together with the residency permit that comes with it",
           "renting and buying property", "setting up a business"],
    p2="To round off the package, you can also book assistance with us for your new start in everyday life in Encarnación — for example, for school or doctor's appointments in your own language.",
    p3="Anything else you need? Let us know…",
    p4='After all, our motto is: "Nothing is impossible!" We find the right way to make your dreams a reality. Get in touch. Your initial inquiry is free of charge; further in-depth advice is provided according to our <a href="{stoimost}">rates</a>.',
    more="read more…",
    more_p="We are a service company and act as the link between you and the people needed for a smooth process — such as authorities, notaries, lawyers and real estate agents. We have been through the process ourselves, and our reliable contacts grew out of that experience. This allows us to support you with confidence, with first-hand information and with a solid foundation for your move to Paraguay.",
),
}

SERVICE_ICON = {"usluga-residencia": "residencia", "usluga-realestate": "realestate", "usluga-company": "company"}

# Фоновый фотослайдер hero (13.08.2026, заготовка — по решению заказчика: «H1 надо вынести
# из слайдера», текст первого фото при загрузке = неизменный HOME[lang]["lead"], для
# остальных 5 фото — новые короткие подписи, привязанные к настроению кадра, а не к фактам
# о переезде (числа/сроки — только в основном lead и в разделах ниже, не здесь).
#
# ДОЛГ: локация снимков со скайлайном на другом берегу реки (skyline-sunset и, отчасти,
# beach-day-city) не подтверждена — это Энкарнасьон или Посадас (Аргентина), photographer
# не уточнил. Подписи ниже намеренно НЕ называют конкретный город на этих двух фото —
# см. design/plan-foto-kontenta.md, раздел «долги». Остальные 4 фото (сельский пейзаж,
# два пляжных дневных/закатных кадра, пустой берег) локацию не называют вовсе — риска нет.
HERO_PHOTOS = {
"ru": [
    dict(src="../assets/img/hero/countryside.webp",
         alt="Сельский пейзаж на юге Парагвая — поля и пастбища у реки",
         lead=HOME["ru"]["lead"]),
    dict(src="../assets/img/hero/riverbeach-day.webp",
         alt="Пляжный клуб на реке в Парагвае днём",
         lead="Пляж на реке в получасе от центра — часть обычной недели, а не курортная открытка."),
    dict(src="../assets/img/hero/beach-sunset-people.webp",
         alt="Закат на пляже у реки в Парагвае",
         lead="Закат у воды — не повод для отпуска, а часть будничного вечера."),
    dict(src="../assets/img/hero/skyline-sunset.webp",
         alt="Закат над рекой на юге Парагвая",
         lead="На юге Парагвая вечера не хочется торопить."),
    dict(src="../assets/img/hero/beach-empty-sunset.webp",
         alt="Пустой берег реки на закате",
         lead="Пустой берег и час без спешки — ровно то, ради чего многие сюда переезжают."),
    dict(src="../assets/img/hero/beach-day-city.webp",
         alt="Городской пляж на юге Парагвая днём",
         lead="Город и река — в одной прогулке, а не в разных концах жизни."),
],
"es": [
    dict(src="../assets/img/hero/countryside.webp",
         alt="Paisaje rural en el sur de Paraguay — campos y pasturas junto al río",
         lead=HOME["es"]["lead"]),
    dict(src="../assets/img/hero/riverbeach-day.webp",
         alt="Un club de playa junto al río en Paraguay, de día",
         lead="Una playa de río a media hora del centro — parte de una semana común, no una postal de vacaciones."),
    dict(src="../assets/img/hero/beach-sunset-people.webp",
         alt="Atardecer en una playa junto al río en Paraguay",
         lead="Un atardecer junto al agua no es motivo de vacaciones, sino parte de una tarde cualquiera."),
    dict(src="../assets/img/hero/skyline-sunset.webp",
         alt="Atardecer sobre el río en el sur de Paraguay",
         lead="En el sur de Paraguay no dan ganas de apurar los atardeceres."),
    dict(src="../assets/img/hero/beach-empty-sunset.webp",
         alt="Orilla vacía del río al atardecer",
         lead="Una orilla vacía y una hora sin apuro — justamente lo que muchos buscan al mudarse aquí."),
    dict(src="../assets/img/hero/beach-day-city.webp",
         alt="Playa urbana en el sur de Paraguay durante el día",
         lead="La ciudad y el río, a un paseo de distancia — no en extremos distintos de la vida."),
],
"en": [
    dict(src="../assets/img/hero/countryside.webp",
         alt="Rural landscape in southern Paraguay — fields and pastures by the river",
         lead=HOME["en"]["lead"]),
    dict(src="../assets/img/hero/riverbeach-day.webp",
         alt="A river beach club in Paraguay during the day",
         lead="A river beach half an hour from downtown — part of an ordinary week, not a postcard."),
    dict(src="../assets/img/hero/beach-sunset-people.webp",
         alt="Sunset at a riverside beach in Paraguay",
         lead="A sunset by the water isn't a vacation moment here — it's part of an ordinary evening."),
    dict(src="../assets/img/hero/skyline-sunset.webp",
         alt="Sunset over the river in southern Paraguay",
         lead="In southern Paraguay, evenings aren't something you want to rush."),
    dict(src="../assets/img/hero/beach-empty-sunset.webp",
         alt="Empty riverbank at sunset",
         lead="An empty shore and an unhurried hour — exactly what many people move here for."),
    dict(src="../assets/img/hero/beach-day-city.webp",
         alt="An urban beach in southern Paraguay during the day",
         lead="The city and the river, one walk apart — not opposite ends of daily life."),
],
"de": [
    dict(src="../assets/img/hero/countryside.webp",
         alt="Ländliche Landschaft im Süden Paraguays — Felder und Weiden am Fluss",
         lead=HOME["de"]["lead"]),
    dict(src="../assets/img/hero/riverbeach-day.webp",
         alt="Ein Flussstrand-Club in Paraguay am Tag",
         lead="Ein Flussstrand eine halbe Stunde vom Zentrum — Teil einer gewöhnlichen Woche, keine Urlaubspostkarte."),
    dict(src="../assets/img/hero/beach-sunset-people.webp",
         alt="Sonnenuntergang an einem Flussstrand in Paraguay",
         lead="Ein Sonnenuntergang am Wasser ist hier kein Urlaubsmoment, sondern Teil eines gewöhnlichen Abends."),
    dict(src="../assets/img/hero/skyline-sunset.webp",
         alt="Sonnenuntergang über dem Fluss im Süden Paraguays",
         lead="Im Süden Paraguays möchte man die Abende nicht hetzen."),
    dict(src="../assets/img/hero/beach-empty-sunset.webp",
         alt="Leeres Flussufer bei Sonnenuntergang",
         lead="Ein leeres Ufer und eine Stunde ohne Eile — genau das, weswegen viele hierher ziehen."),
    dict(src="../assets/img/hero/beach-day-city.webp",
         alt="Ein Stadtstrand im Süden Paraguays am Tag",
         lead="Stadt und Fluss, einen Spaziergang voneinander entfernt — keine gegensätzlichen Enden des Alltags."),
],
}

HERO_UI = {
    "ru": dict(region="Фото Парагвая — слайдер", prev="Предыдущее фото", next="Следующее фото",
               pause="Остановить автопрокрутку", play="Включить автопрокрутку",
               slide_n=lambda i, n, alt: f"Фото {i} из {n}: {alt}"),
    "es": dict(region="Fotos de Paraguay — carrusel", prev="Foto anterior", next="Foto siguiente",
               pause="Pausar el avance automático", play="Reanudar el avance automático",
               slide_n=lambda i, n, alt: f"Foto {i} de {n}: {alt}"),
    "en": dict(region="Photos of Paraguay — slider", prev="Previous photo", next="Next photo",
               pause="Pause autoplay", play="Resume autoplay",
               slide_n=lambda i, n, alt: f"Photo {i} of {n}: {alt}"),
    "de": dict(region="Fotos aus Paraguay — Slider", prev="Vorheriges Foto", next="Nächstes Foto",
               pause="Automatischen Wechsel anhalten", play="Automatischen Wechsel fortsetzen",
               slide_n=lambda i, n, alt: f"Foto {i} von {n}: {alt}"),
}

# Слайдер с инфографикой на Главной (12.08.2026, вторая версия) — те же 8 тем и настоящих
# графика динамики, что и на хабе «Парагвай для переезда» (pages_paragvay_hub.py), переведены
# на все 4 языка, т.к. Главная, в отличие от хаба, полностью многоязычна. Без ссылок
# «Подробнее»: хаб (куда логично вели бы 6 из 8 слайдов) — RU-only раздел, ссылка на него с
# ES/EN/DE-версий Главной вела бы в никуда. Данные и переводы — chart_data.py.
STATS_H2 = {"ru": "Парагвай в цифрах", "es": "Paraguay en cifras", "en": "Paraguay in numbers", "de": "Paraguay in Zahlen"}

# Полоса доверия «печатями» (12.08.2026, седьмая правка) — по замечанию заказчика:
# кольцевая надпись была смещена к внешнему кольцу (не по центру зазора — поправлено
# в геометрии seal_svg()), внизу печати пустовало место. Решение — вернуть вторую,
# поясняющую надпись, но не под печатью (как было в пятой правке), а ВТОРОЙ дугой
# внизу самой печати; левый/правый бока зазора между кольцами заполнены звёздами,
# чтобы по всему кольцу не оставалось пустых промежутков. Каждый кортеж: (иконка из
# ICONS, цвет, top — короткий заголовок сверху, bottom — короткое пояснение снизу
# (те же формулировки, что были в пятой правке до того, как их временно объединили
# с заголовком), aria — полный смысл с источником для читалок экрана).
# Печати кликабельны (12.08.2026, декор-фаза 1.1) — каждая ведёт на страницу-первоисточник
# того же утверждения, где оно повторено отдельной "эхо"-печатью: stamp/red → «Стоимость»,
# shield/blue → «О компании» (там же конфиденциальность), honest/red → «Процесс и сроки»
# (там же первоисточник цитаты DNM), contract/blue → «О компании» (тот же договор). 6-й элемент
# кортежа — pid страницы-цели для L(lang).
SEALS = {
"ru": [
    ("stamp", "red", "Фиксированная цена", "Сумма не меняется",
     "Фиксированная цена: сумма не меняется в процессе работы", "stoimost"),
    ("shield", "blue", "Конфиденциальность", "Соглашение с каждым клиентом",
     "Конфиденциальность: отдельное соглашение с каждым клиентом", "o-kompanii"),
    ("honest", "red", "Без ложных обещаний", "Срок 7–8 лет, не «за год»",
     "Без ложных обещаний: реальный срок — 7–8 лет, а не «за один год», по словам директора DNM (ABC Color, 04.05.2026)", "protsess"),
    ("contract", "blue", "Договорённость до оплаты", "Условия — письменно",
     "Договорённость до оплаты: условия зафиксированы письменно, а не на словах", "o-kompanii"),
],
"es": [
    ("stamp", "red", "Precio fijo", "El monto no cambia",
     "Precio fijo: el monto no cambia durante el proceso", "stoimost"),
    ("shield", "blue", "Confidencialidad", "Acuerdo con cada cliente",
     "Confidencialidad: un acuerdo aparte con cada cliente", "o-kompanii"),
    ("honest", "red", "Sin promesas falsas", "7–8 años, no «un año»",
     "Sin promesas falsas: el plazo real es de 7–8 años, no «en un año», según el director de la DNM (ABC Color, 04.05.2026)", "protsess"),
    ("contract", "blue", "Acuerdo antes del pago", "Condiciones por escrito",
     "Acuerdo antes del pago: las condiciones constan por escrito, no de palabra", "o-kompanii"),
],
"en": [
    ("stamp", "red", "Fixed price", "The amount doesn't change",
     "Fixed price: the amount doesn't change during the process", "stoimost"),
    ("shield", "blue", "Confidentiality", "A separate agreement",
     "Confidentiality: a separate agreement with every client", "o-kompanii"),
    ("honest", "red", "No false promises", "7–8 years, not \"one year\"",
     "No false promises: the real timeline is 7–8 years, not \"one year,\" according to the DNM director (ABC Color, 05/04/2026)", "protsess"),
    ("contract", "blue", "Agreement before payment", "Terms in writing",
     "Agreement before payment: the terms are set out in writing, not just spoken", "o-kompanii"),
],
"de": [
    ("stamp", "red", "Festpreis", "Der Betrag ändert sich nicht",
     "Festpreis: der Betrag ändert sich während des Prozesses nicht", "stoimost"),
    ("shield", "blue", "Vertraulichkeit", "Vereinbarung pro Mandant",
     "Vertraulichkeit: eine gesonderte Vereinbarung mit jedem Mandanten", "o-kompanii"),
    ("honest", "red", "Keine falschen Versprechen", "7–8 Jahre, nicht „ein Jahr“",
     "Keine falschen Versprechen: die reale Frist beträgt 7–8 Jahre, nicht „ein Jahr“, laut dem Direktor der DNM (ABC Color, 04.05.2026)", "protsess"),
    ("contract", "blue", "Vereinbarung vor Zahlung", "Bedingungen schriftlich",
     "Vereinbarung vor Zahlung: die Bedingungen stehen schriftlich fest, nicht nur mündlich", "o-kompanii"),
],
}

# Пересборка Главной (12.08.2026, третья правка) — по прямому замечанию заказчика: «оформление
# текста не нравится, суть не соответствует Главной, начинается со второстепенных вещей».
# Пять сплошных абзацев (p1–p5) заменены на 3 тизера по образцу уже одобренного hub-паттерна
# (заголовок + 2–3 предложения + «Подробнее →») — тот же `.card`, без нового визуального языка.
# Текст тизеров — не новый контент, а сжатые версии уже утверждённых `lead` с целевых страниц
# («Как мы работаем», «О компании», «Кейсы и отзывы»), как и в своё время для hub-лендинга.
TEASERS_H2 = {"ru": "Узнать больше", "es": "Más información", "en": "Learn more", "de": "Mehr erfahren"}

TEASERS = {
"ru": [
    ("kak-my-rabotaem", "Как мы работаем",
     "Пошаговая дорожная карта с честными сроками — и прямой разговор о рисках и трудностях "
     "переезда, без нагнетания, но и без замалчивания."),
    ("o-kompanii", "О компании",
     "Мы решаем один узкий вопрос: как переехать так, чтобы через два года не разбираться с "
     "последствиями упущенной детали в документах. Чёткая договорённость об объёме и стоимости "
     "работ, реальная команда — без анонимности."),
    ("keisy", "Кейсы и отзывы",
     "Иллюстративные сценарии, а не реальные случаи клиентов: типичные обобщённые истории — резидентура, инвестиции, бизнес и честный разговор "
     "о трудностях первого года. Имена и фото не публикуем — по условиям соглашения о "
     "конфиденциальности."),
],
"es": [
    ("kak-my-rabotaem", "Cómo trabajamos",
     "Una hoja de ruta paso a paso con plazos honestos — y una conversación directa sobre los "
     "riesgos y dificultades de la mudanza, sin alarmismo, pero sin ocultar nada."),
    ("o-kompanii", "Sobre nosotros",
     "Resolvemos una sola cuestión: cómo mudarse de forma que, dos años después, no tenga que "
     "lidiar con las consecuencias de un detalle pasado por alto en los documentos. Un acuerdo "
     "claro sobre el alcance y el costo, un equipo real — sin anonimato."),
    ("keisy", "Casos y testimonios",
     "Escenarios ilustrativos, no casos reales de clientes: historias típicas y generalizadas — residencia, inversiones, negocios y una "
     "conversación honesta sobre las dificultades del primer año. No publicamos nombres ni fotos, "
     "según nuestro acuerdo de confidencialidad."),
],
"en": [
    ("kak-my-rabotaem", "How We Work",
     "A step-by-step roadmap with honest timelines — and a direct conversation about the risks "
     "and difficulties of relocating, without alarmism, but without hiding anything either."),
    ("o-kompanii", "About Us",
     "We solve one narrow problem: how to move in a way that means, two years later, you're not "
     "dealing with the consequences of one overlooked detail in your paperwork. A clear agreement "
     "on scope and price, a real team — no anonymity."),
    ("keisy", "Case Studies",
     "Illustrative scenarios, not real client cases: typical, generalized stories — residency, investment, business, and an honest look "
     "at the difficulties of the first year. We don't publish names or photos, under our "
     "confidentiality agreement."),
],
"de": [
    ("kak-my-rabotaem", "Wie wir arbeiten",
     "Ein Schritt-für-Schritt-Fahrplan mit ehrlichen Fristen — und ein direktes Gespräch über die "
     "Risiken und Schwierigkeiten des Umzugs, ohne Panikmache, aber auch ohne etwas zu verschweigen."),
    ("o-kompanii", "Über uns",
     "Wir lösen eine eng umrissene Frage: Wie zieht man so um, dass man zwei Jahre später nicht "
     "mit den Folgen eines übersehenen Details in den Unterlagen dasteht. Eine klare Vereinbarung "
     "über Umfang und Kosten, ein echtes Team — ohne Anonymität."),
    ("keisy", "Fallstudien",
     "Beispielszenarien, keine realen Mandantenfälle: typische, verallgemeinerte Geschichten — Aufenthaltsgenehmigung, Investitionen, Geschäft "
     "und ein ehrlicher Blick auf die Schwierigkeiten des ersten Jahres. Wir veröffentlichen keine "
     "Namen oder Fotos — gemäß unserer Vertraulichkeitsvereinbarung."),
],
}

for lang, t in HOME.items():
    l = L(lang)
    w = WELCOME[lang]
    teaser_cards = "\n      ".join(
        f'<div class="card"><h3>{title}</h3><p>{desc}</p><a class="card-link" href="{l[page_id]}">{t["more"]}</a></div>'
        for page_id, title, desc in TEASERS[lang]
    )
    seal_row = "\n      ".join(
        f'<div class="seal"><a href="{l[link_pid]}" aria-label="{aria}">{seal_svg(icon, top, bottom, "seal-"+color, aria, uid=f"{lang}-{i}")}</a></div>'
        for i, (icon, color, top, bottom, aria, link_pid) in enumerate(SEALS[lang])
    )
    service_cards = "\n      ".join(
        f'<div class="card"><div class="icon">{ICONS[SERVICE_ICON[pid]]}</div><h3>{NAV_LABELS[lang][pid]}</h3>'
        f'<p>{t["svc_desc"][pid]}</p><a class="card-link" href="{l[pid]}">{t["more"]}</a></div>'
        for pid in SERVICE_ORDER
    )
    welcome_items = "".join(f"<li>{it}</li>" for it in w["items"])
    hero = hero_photo_slider(HERO_PHOTOS[lang], HERO_UI[lang], slider_id=f"{lang}-home-hero-photo")
    home_body = f"""
<section class="hero hero--photo">
  {hero["photos"]}
  <div class="wrap hero-photo-content">
    <p class="kicker">{t["kicker"]}</p>
    <h1>{t["h1"]}</h1>
    <p class="lead">{t["lead"]}</p>
    <div class="hero-actions">
      <a class="btn" href="{l['kontakty']}">{t["cta1"]}</a>
      <a class="btn btn-outline" href="{l['uslugi']}">{t["cta2"]}</a>
    </div>
    {hero["controls"]}
  </div>
  {hero["lead_variants"]}
</section>
{hero["script"]}

<section class="welcome" id="willkommen">
  <div class="prose">
    <h2>{w["h2"]}</h2>
    <p>{w["p1"]}</p>
    <p>{w["list_intro"]}</p>
    <ul>{welcome_items}</ul>
    <p>{w["p2"]}</p>
    <p>{w["p3"]}</p>
    <p>{w["p4"].format(**l)}</p>
    <details>
      <summary>{w["more"]}</summary>
      <p>{w["more_p"]}</p>
    </details>
  </div>
</section>

<section style="padding-top:0;">
  <div class="wrap">
    <div class="seal-row">
      {seal_row}
    </div>
  </div>
</section>

<section class="section-alt">
  <div class="wrap">
    <h2 style="margin-top:0">{t["services_h2"]}</h2>
    <div class="grid grid-3">
      {service_cards}
    </div>
  </div>
</section>

<section>
  <div class="wrap">
    <h2 style="margin-top:0">{STATS_H2[lang]}</h2>
    {chart_slider(
        [dict(svg=render_topic(ct), title=ct["title"], caption=ct["caption"], href=ct["href"])
         for ct in build_topics(lang) if ct["key"] != "life"],
        UI_LABELS[lang], slider_id="home-stats-slider",
    )}
  </div>
</section>

<section class="section-alt">
  <div class="wrap">
    <h2 style="margin-top:0">{TEASERS_H2[lang]}</h2>
    <div class="grid grid-3">
      {teaser_cards}
    </div>
  </div>
</section>

<div class="prose">
  <div class="final-cta">
    <h2>{t["final_h2"]}</h2>
    <p>{t["final_p"].format(**l)}</p>
    <a class="btn" href="{l['kontakty']}">{t["final_cta"]}</a>
  </div>
</div>
"""
    page("home", lang, t["title"], t["description"], home_body,
         extra_schema=[ORG_SCHEMA, schema_breadcrumb([(NAV_LABELS[lang]["home"], f"/{lang}/")])])

# =========================================================== УСЛУГИ / SERVICES
# 19.12.2026 — раздел перестроен по письму заказчицы: три услуги со своими страницами
# (pages_uslugi_stranitsy.py) + дополнительный пункт «Begleitung im Alltag» без своей страницы
# (блок id=ALLTAG_ANCHOR; сюда ведёт 301 со старой «Медицинского сопровождения»).
# DE — утверждённый текст, RU/ES/EN — переводы. {stoimost} — ссылка на «Preise».

USLUGI_PAGE = {
"de": dict(
    title="Leistungen in Paraguay: Cédula, Immobilien, Geschäftsgründung | Grand Paraguay",
    description="Aufenthaltsgenehmigung und Cédula, Mieten und Kaufen von Immobilien, Geschäftsgründung in Paraguay — dazu Begleitung im Alltag in Encarnación. Erstanfrage kostenfrei.",
    h1="Unsere Leistungen",
    lead="Mit persönlicher Erfahrung und einem seriösen Team gestalten wir Ihren Start in Paraguay sicher und einfach. Als Dienstleistungsunternehmen sind wir das Bindeglied zwischen Ihnen und den Behörden, Notaren, Rechtsanwälten und Immobilienmaklern, die für einen reibungslosen Ablauf nötig sind.",
    desc={
      "usluga-residencia": "Die Cédula ist das paraguayische Ausweisdokument und die Grundlage für Ihr Leben im Land. Wir stellen Ihre Unterlagen zusammen, prüfen sie vor der Einreichung und begleiten Sie von der befristeten bis zur unbefristeten Aufenthaltsgenehmigung.",
      "usluga-realestate": "Ob Miete oder Kauf: Wir unterstützen Sie bei der Suche, prüfen Verträge und Eigentumsverhältnisse und begleiten den Abschluss gemeinsam mit unabhängigen Notaren und Immobilienmaklern vor Ort.",
      "usluga-company": "Wir beraten Sie zur passenden Rechtsform und koordinieren die Eintragung Ihres Unternehmens, die Steuernummer und das Firmenkonto. Auch die Verlegung eines bestehenden Unternehmens nach Paraguay und den Erwerb eines laufenden Betriebs begleiten wir.",
    },
    extra_h2="Zusätzlich buchbar",
    alltag="Um das Paket abzurunden, begleiten wir Sie auf Wunsch in Ihrer Landessprache durch die ersten Schritte im neuen Alltag: bei der Anmeldung an der Schule, bei Arzt- und Klinikterminen und bei Behördengängen. Zur Wahl einer Krankenversicherung nennen wir Ihnen bewährte Anbieter.",
    closing='Weitere Wünsche? Sprechen Sie uns an. Die Erstanfrage ist kostenfrei; jede weitere, eingehende Beratung erfolgt nach unseren <a href="{stoimost}">Tarifen</a>.',
    note="Über Anträge entscheiden ausschließlich die zuständigen Behörden; ein bestimmtes Ergebnis oder eine bestimmte Frist können wir nicht zusichern.",
    cta="Beratung anfragen",
),
"ru": dict(
    title="Услуги в Парагвае: седула, недвижимость, открытие бизнеса | Grand Paraguay",
    description="ВНЖ и седула, аренда и покупка недвижимости, открытие бизнеса в Парагвае — а также сопровождение в повседневной жизни в Энкарнасьоне. Первичное обращение — бесплатно.",
    h1="Наши услуги",
    lead="Опираясь на личный опыт и серьёзную команду, мы делаем ваш старт в Парагвае надёжным и простым. Как сервисная компания мы — связующее звено между вами и ведомствами, нотариусами, адвокатами и риелторами, которые нужны, чтобы всё прошло гладко.",
    desc={
      "usluga-residencia": "Седула — парагвайское удостоверение личности и основа вашей жизни в стране. Мы собираем ваши документы, проверяем их до подачи и сопровождаем вас от временного до постоянного вида на жительство.",
      "usluga-realestate": "Аренда или покупка — мы помогаем с поиском, проверяем договоры и права собственности и сопровождаем сделку вместе с независимыми нотариусами и риелторами на месте.",
      "usluga-company": "Мы консультируем по выбору правовой формы и координируем регистрацию компании, налоговый номер и корпоративный счёт. Сопровождаем также перенос действующей компании в Парагвай и покупку работающего бизнеса.",
    },
    extra_h2="Дополнительно",
    alltag="Чтобы пакет был полным, по вашему желанию мы сопровождаем вас на вашем родном языке в первые шаги новой повседневной жизни: при записи в школу, на приёмах у врача и в клинике, при визитах в ведомства. По выбору медицинской страховки назовём проверенных страховщиков.",
    closing='Есть другие пожелания? Свяжитесь с нами. Первичное обращение бесплатно; все дальнейшие подробные консультации — по нашим <a href="{stoimost}">тарифам</a>.',
    note="Решения по заявлениям принимают исключительно компетентные ведомства; мы не можем гарантировать определённый результат или срок.",
    cta="Оставить заявку на консультацию",
),
"es": dict(
    title="Servicios en Paraguay: cédula, inmuebles, constitución de empresas | Grand Paraguay",
    description="Residencia y cédula, alquiler y compra de inmuebles, constitución de empresas en Paraguay, además de acompañamiento en la vida diaria en Encarnación. Primera consulta sin costo.",
    h1="Nuestros servicios",
    lead="Con experiencia personal y un equipo serio, hacemos que su comienzo en Paraguay sea seguro y sencillo. Como empresa de servicios, somos el nexo entre usted y las autoridades, escribanos, abogados y agentes inmobiliarios necesarios para un proceso sin contratiempos.",
    desc={
      "usluga-residencia": "La cédula es el documento de identidad paraguayo y la base de su vida en el país. Reunimos sus documentos, los revisamos antes de presentarlos y lo acompañamos desde la residencia temporal hasta la permanente.",
      "usluga-realestate": "Ya sea alquiler o compra: lo ayudamos en la búsqueda, revisamos contratos y títulos de propiedad y acompañamos la firma junto con escribanos independientes y agentes inmobiliarios locales.",
      "usluga-company": "Lo asesoramos sobre la forma jurídica adecuada y coordinamos la inscripción de su empresa, el número de contribuyente y la cuenta empresarial. También acompañamos el traslado de una empresa existente a Paraguay y la compra de un negocio en marcha.",
    },
    extra_h2="Servicio adicional",
    alltag="Para completar el paquete, si lo desea lo acompañamos en su propio idioma en los primeros pasos de su nueva vida diaria: en la inscripción escolar, en citas médicas y en clínicas, y en trámites ante las autoridades. Para elegir un seguro médico, le indicamos aseguradoras de confianza.",
    closing='¿Tiene otros deseos? Contáctenos. La primera consulta es sin costo; todo asesoramiento posterior y en profundidad se rige por nuestras <a href="{stoimost}">tarifas</a>.',
    note="Las decisiones sobre las solicitudes corresponden exclusivamente a las autoridades competentes; no podemos garantizar un resultado ni un plazo determinados.",
    cta="Solicitar una consulta",
),
"en": dict(
    title="Services in Paraguay: Cédula, Property, Business Setup | Grand Paraguay",
    description="Residency and cédula, renting and buying property, setting up a business in Paraguay — plus everyday assistance in Encarnación. Your initial inquiry is free of charge.",
    h1="Our Services",
    lead="With personal experience and a professional team, we make your start in Paraguay safe and simple. As a service company, we are the link between you and the authorities, notaries, lawyers and real estate agents needed for a smooth process.",
    desc={
      "usluga-residencia": "The cédula is Paraguay's identity document and the foundation of your life in the country. We compile your documents, check them before filing and guide you from temporary to permanent residency.",
      "usluga-realestate": "Whether renting or buying: we help with the search, review contracts and ownership, and support the closing together with independent notaries and local real estate agents.",
      "usluga-company": "We advise you on the right legal form and coordinate your company's registration, tax number and business account. We also support relocating an existing company to Paraguay and acquiring a running business.",
    },
    extra_h2="Also available",
    alltag="To round off the package, we can accompany you in your own language through the first steps of your new everyday life: school enrollment, doctor's and clinic appointments, and dealings with the authorities. For choosing health insurance, we can name reliable providers.",
    closing='Anything else you need? Get in touch. Your initial inquiry is free of charge; any further in-depth advice is provided according to our <a href="{stoimost}">rates</a>.',
    note="Decisions on applications rest solely with the competent authorities; we cannot guarantee a particular outcome or timeframe.",
    cta="Request a consultation",
),
}

for lang, t in USLUGI_PAGE.items():
    l = L(lang)
    more = HOME[lang]["more"]
    cards_html = "".join(f"""
    <article id="{SERVICE_ICON[pid]}" class="card" style="margin-bottom:24px;">
      <div class="icon">{ICONS[SERVICE_ICON[pid]]}</div>
      <h2 style="margin-top:0;font-size:20px;">{NAV_LABELS[lang][pid]}</h2>
      <p style="font-size:16px;">{t["desc"][pid]}</p>
      <a class="card-link" href="{l[pid]}">{more}</a>
    </article>""" for pid in SERVICE_ORDER)
    uslugi_body = f"""
{breadcrumbs([(NAV_LABELS[lang]["home"], l['home']), (NAV_LABELS[lang]["uslugi"], None)])}
<section class="hero" style="padding-top:24px;">
  <div class="wrap"><h1>{t["h1"]}</h1>
  <p class="lead">{t["lead"]}</p>
  </div>
</section>
<section style="padding-top:0;">
  <div class="prose">
    {cards_html}
    <h2>{t["extra_h2"]}</h2>
    <article id="{ALLTAG_ANCHOR}" class="card" style="margin-bottom:24px;">
      <div class="icon">{ICONS['medicina']}</div>
      <h3>{NAV_LABELS[lang]["alltag"]}</h3>
      <p style="font-size:16px;">{t["alltag"]}</p>
    </article>
    <p>{t["closing"].format(**l)}</p>
    <p class="service-note">{t["note"]}</p>
  </div>
</section>
<div class="prose">
  <div class="final-cta">
    <h2>{HOME[lang]["final_h2"]}</h2>
    <a class="btn" href="{l['kontakty']}">{t["cta"]}</a>
  </div>
</div>
"""
    schemas = [schema_breadcrumb([(NAV_LABELS[lang]["home"], f"/{lang}/"), (NAV_LABELS[lang]["uslugi"], f"/{lang}/{l['uslugi']}")])]
    for pid in SERVICE_ORDER + ["alltag"]:
        schemas.append({"@context": "https://schema.org", "@type": "Service", "name": NAV_LABELS[lang][pid],
                         "provider": {"@type": "Organization", "name": "Fortuna Vida E.A.S."}, "areaServed": "Paraguay"})
    page("uslugi", lang, t["title"], t["description"], uslugi_body, extra_schema=schemas)
