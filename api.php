<?php
// Minimal SFF (True) lookup API — tokens & other systems removed
// Usage:
//   index.php?type=phone&value=089xxxxxxx
//   index.php?type=idcard&value=1xxxxxxxxxxxxx

header('Content-Type: application/json; charset=utf-8');

// ---- Config (provided by user) ----
$SFF_LOGIN_URL   = "https://sff-dealer.truecorp.co.th/login";
$SFF_SESSION_FILE= __DIR__ . "/session_sff.json";
$SFF_USERNAME    = "10012599";
$SFF_PASSWORD    = "Keawkeaw106*";
$SFF_SESSION_TTL = 6 * 60 * 60; // 6h

// ---- Helpers ----
function sff_login_and_save_session($username, $password, $session_file) {
    $loginUrl = "https://sff-dealer.truecorp.co.th/login";
    $ch = curl_init();
    curl_setopt_array($ch, [
        CURLOPT_URL => $loginUrl,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_HEADER => true,
        CURLOPT_POST => true,
        CURLOPT_POSTFIELDS => http_build_query([
            "username" => $username,
            "password" => $password
        ]),
        CURLOPT_SSL_VERIFYPEER => false,
        CURLOPT_FOLLOWLOCATION => false,
        CURLOPT_TIMEOUT => 20,
        CURLOPT_USERAGENT => "Mozilla/5.0"
    ]);
    $response = curl_exec($ch);
    if ($response === false) {
        $err = curl_error($ch);
        curl_close($ch);
        echo json_encode(["status"=>"error","message"=>"login curl error","error"=>$err], JSON_UNESCAPED_UNICODE|JSON_PRETTY_PRINT);
        exit;
    }
    $header_size = curl_getinfo($ch, CURLINFO_HEADER_SIZE);
    $header = substr($response, 0, $header_size);
    curl_close($ch);

    // Extract cookies
    preg_match_all('/Set-Cookie:\s*([^;]*)/mi', $header, $matches);
    $cookies = [];
    foreach($matches[1] as $cookie) {
        parse_str($cookie, $cookieArr);
        $cookies = array_merge($cookies, $cookieArr);
    }

    $data = [
        "timestamp" => time(),
        "cookies"   => $cookies
    ];
    file_put_contents($session_file, json_encode($data, JSON_UNESCAPED_UNICODE|JSON_PRETTY_PRINT));
    return $data;
}

function get_sff_session() {
    global $SFF_SESSION_FILE, $SFF_USERNAME, $SFF_PASSWORD, $SFF_SESSION_TTL;
    if (file_exists($SFF_SESSION_FILE)) {
        $data = json_decode(file_get_contents($SFF_SESSION_FILE), true);
        if ($data && isset($data['timestamp']) && (time() - $data['timestamp'] < $SFF_SESSION_TTL)) {
            return $data;
        }
    }
    return sff_login_and_save_session($SFF_USERNAME, $SFF_PASSWORD, $SFF_SESSION_FILE);
}

function sff_request($url) {
    $session = get_sff_session();
    $cookie_str = [];
    if (isset($session['cookies']) && is_array($session['cookies'])) {
        foreach($session['cookies'] as $k=>$v) {
            $cookie_str[] = "$k=$v";
        }
    }
    $cookie_str = implode("; ", $cookie_str);

    $ch = curl_init();
    curl_setopt_array($ch, [
        CURLOPT_URL => $url,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_SSL_VERIFYPEER => false,
        CURLOPT_FOLLOWLOCATION => true,
        CURLOPT_HTTPHEADER => [
            "User-Agent: Mozilla/5.0",
            "Cookie: $cookie_str"
        ],
        CURLOPT_TIMEOUT => 20
    ]);
    $response = curl_exec($ch);
    if ($response === false) {
        $err = curl_error($ch);
        curl_close($ch);
        return ["status"=>"ERROR","error"=>"curl","message"=>$err];
    }
    curl_close($ch);

    // Upstream returns JSON already
    $data = json_decode($response, true);
    if ($data === null) {
        // Not JSON – return raw
        return ["status"=>"RAW","body"=>$response];
    }
    return $data;
}

// ---- Main ----
$type  = $_GET['type']  ?? null; // phone | idcard
$value = $_GET['value'] ?? null;

if (!$type || !$value) {
    echo json_encode([
        "status"=>"error",
        "message"=>"ต้องระบุ type (phone|idcard) และ value"
    ], JSON_UNESCAPED_UNICODE|JSON_PRETTY_PRINT);
    exit;
}

if ($type === "phone") {
    $url = "https://sff-dealer.truecorp.co.th/profiles/customer/get?product-id-name=msisdn&product-id-number=" . urlencode($value);
} elseif ($type === "idcard") {
    $url = "https://sff-dealer.truecorp.co.th/profiles/customer/get?certificateid=" . urlencode($value);
} else {
    echo json_encode(["status"=>"error","message"=>"type ต้องเป็น phone หรือ idcard เท่านั้น"], JSON_UNESCAPED_UNICODE|JSON_PRETTY_PRINT);
    exit;
}

$customerResult = sff_request($url);

// ดึง id-number จากผลลัพธ์เพื่อค้นหาข้อมูลผลิตภัณฑ์
$idNumber = null;
if (isset($customerResult['response-data']['id-number'])) {
    $idNumber = $customerResult['response-data']['id-number'];
} elseif ($type === "idcard") {
    // ถ้า type=idcard ใช้ค่าที่ส่งมาเลย
    $idNumber = $value;
}

// ค้นหาข้อมูลผลิตภัณฑ์จาก id-number
$productResult = null;
if ($idNumber) {
    $productUrl = "https://sff-dealer.truecorp.co.th/profiles/tmv/customer/get-product-by-idnumber?id-number=" . urlencode($idNumber) . "&customer-type=I%7CP";
    $productResult = sff_request($productUrl);
}

// รวมผลลัพธ์
$response = [
    "status" => "success",
    "type"   => $type,
    "value"  => $value,
    "customer" => $customerResult,
];

if ($productResult !== null) {
    $response["products"] = $productResult;
}

echo json_encode($response, JSON_UNESCAPED_UNICODE|JSON_PRETTY_PRINT);