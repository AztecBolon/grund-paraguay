<?php
// Приём заявок с формы на странице «Контакты» (RU/ES/EN/DE).
// Письмо уходит на RECIPIENT; копия каждой заявки дописывается в LOG_FILE вне public_html,
// чтобы заявка не потерялась, если письмо не дойдёт. Деплоится через .cpanel.yml в public_html/api/.

declare(strict_types=1);

const RECIPIENT   = 'office@fortuna-vida.com.py';
const SENDER      = 'noreply@grandparaguay.com';
const SITE_HOST   = 'grandparaguay.com';
// Каталог вне public_html; переменная окружения — только для локальной проверки.
define('DATA_DIR', getenv('ZAYAVKA_DATA_DIR') ?: '/home/k70mg18guesm/zayavki');
define('LOG_FILE', DATA_DIR . '/zayavki.jsonl');
define('RATE_FILE', DATA_DIR . '/rate.json');
const RATE_LIMIT  = 5;     // заявок
const RATE_WINDOW = 600;   // секунд, с одного IP
const MIN_FILL_SECONDS = 3; // быстрее человек форму не заполнит

$wantsJson = (($_SERVER['HTTP_ACCEPT'] ?? '') !== '' && str_contains($_SERVER['HTTP_ACCEPT'], 'application/json'));

function respond(bool $ok, string $code, bool $json, string $lang): void {
    if ($json) {
        http_response_code($ok ? 200 : ($code === 'rate' ? 429 : 400));
        header('Content-Type: application/json; charset=utf-8');
        header('Cache-Control: no-store');
        echo json_encode(['ok' => $ok, 'code' => $code]);
    } else {
        // Без JavaScript: возвращаем на страницу контактов с результатом в адресе.
        $pages = ['ru' => 'kontakty.html', 'es' => 'contacto.html', 'en' => 'contact.html', 'de' => 'kontakt.html'];
        $page = $pages[$lang] ?? $pages['ru'];
        header('Location: https://' . SITE_HOST . '/' . (isset($pages[$lang]) ? $lang : 'ru') . '/' . $page
            . '?zayavka=' . ($ok ? 'ok' : 'error') . '#zayavka', true, 303);
    }
    exit;
}

function clean(string $s, int $max): string {
    $s = str_replace("\0", '', $s);
    $s = preg_replace('/\r\n?/', "\n", $s) ?? '';
    if (!preg_match('//u', $s)) {                       // битый UTF-8 — выбрасываем мусор
        $s = (string)@iconv('UTF-8', 'UTF-8//IGNORE', $s);
    }
    $s = trim($s);
    if (function_exists('mb_substr')) {
        return mb_substr($s, 0, $max, 'UTF-8');
    }
    return preg_match('/^.{0,' . $max . '}/su', $s, $m) ? $m[0] : '';
}

function one_line(string $s): string {
    return trim(preg_replace('/[\r\n\t]+/', ' ', $s) ?? '');
}

$lang = (string)($_POST['lang'] ?? 'ru');
if (!in_array($lang, ['ru', 'es', 'en', 'de'], true)) { $lang = 'ru'; }

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    header('Allow: POST');
    http_response_code(405);
    exit;
}

// Запросы только с самого сайта.
$origin = $_SERVER['HTTP_ORIGIN'] ?? ($_SERVER['HTTP_REFERER'] ?? '');
if ($origin !== '') {
    $host = parse_url($origin, PHP_URL_HOST) ?: '';
    if ($host !== SITE_HOST && $host !== 'www.' . SITE_HOST) {
        respond(false, 'origin', $wantsJson, $lang);
    }
}

// Ловушки для ботов: скрытое поле должно быть пустым, форма не может быть заполнена мгновенно.
if (trim((string)($_POST['website'] ?? '')) !== '') {
    respond(true, 'ok', $wantsJson, $lang); // боту отвечаем «успехом», ничего не отправляя
}
$started = (int)($_POST['ts'] ?? 0);
if ($started > 0 && (time() - intdiv($started, 1000)) < MIN_FILL_SECONDS) {
    respond(true, 'ok', $wantsJson, $lang);
}

$name    = one_line(clean((string)($_POST['name'] ?? ''), 200));
$contact = one_line(clean((string)($_POST['contact'] ?? ''), 200));
$message = clean((string)($_POST['message'] ?? ''), 5000);
$page    = one_line(clean((string)($_POST['page'] ?? ''), 300));

if ($name === '' || $contact === '') {
    respond(false, 'invalid', $wantsJson, $lang);
}

if (!is_dir(DATA_DIR)) {
    @mkdir(DATA_DIR, 0700, true);
}

// Ограничение частоты по IP (храним только хэш IP).
$ip = $_SERVER['REMOTE_ADDR'] ?? '';
$ipKey = hash('sha256', $ip . '|grandparaguay');
$now = time();
$fh = @fopen(RATE_FILE, 'c+');
if ($fh) {
    flock($fh, LOCK_EX);
    $data = json_decode(stream_get_contents($fh) ?: '{}', true) ?: [];
    foreach ($data as $k => $times) {
        $data[$k] = array_values(array_filter((array)$times, fn($t) => $t > $now - RATE_WINDOW));
        if (!$data[$k]) unset($data[$k]);
    }
    if (count($data[$ipKey] ?? []) >= RATE_LIMIT) {
        flock($fh, LOCK_UN); fclose($fh);
        respond(false, 'rate', $wantsJson, $lang);
    }
    $data[$ipKey][] = $now;
    ftruncate($fh, 0); rewind($fh);
    fwrite($fh, json_encode($data));
    fflush($fh); flock($fh, LOCK_UN); fclose($fh);
}

$when = gmdate('Y-m-d H:i:s') . ' UTC';
$entry = [
    'time' => $when, 'lang' => $lang, 'name' => $name, 'contact' => $contact,
    'message' => $message, 'page' => $page,
];

// 1) Копия в файл — до отправки письма.
$saved = @file_put_contents(LOG_FILE, json_encode($entry, JSON_UNESCAPED_UNICODE) . "\n", FILE_APPEND | LOCK_EX) !== false;
if ($saved) { @chmod(LOG_FILE, 0600); }

// 2) Письмо.
$subject = 'Заявка с сайта grandparaguay.com — ' . $name . ' (' . strtoupper($lang) . ')';
$body = "Новая заявка с формы на сайте grandparaguay.com\n\n"
      . "Имя: {$name}\n"
      . "Контакт: {$contact}\n"
      . "Язык страницы: " . strtoupper($lang) . "\n"
      . "Время: {$when}\n"
      . ($page !== '' ? "Страница: {$page}\n" : '')
      . "\nСообщение:\n" . ($message !== '' ? $message : '(пусто)') . "\n";

$headers = [
    'From: Grund Paraguay <' . SENDER . '>',
    'MIME-Version: 1.0',
    'Content-Type: text/plain; charset=UTF-8',
    'Content-Transfer-Encoding: 8bit',
    'X-Mailer: grandparaguay-form',
];
if (filter_var($contact, FILTER_VALIDATE_EMAIL)) {
    $headers[] = 'Reply-To: ' . $contact;
}
$encodedSubject = '=?UTF-8?B?' . base64_encode($subject) . '?=';
$sent = @mail(RECIPIENT, $encodedSubject, $body, implode("\r\n", $headers), '-f' . SENDER);

// Заявка считается принятой, если она сохранена или письмо ушло.
respond($saved || $sent, ($saved || $sent) ? 'ok' : 'server', $wantsJson, $lang);
