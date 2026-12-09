<?php
/**
 * Semilla e2e para CakePHP 2.
 *
 * Preferido: copiá examples/PlaywrightSeedShell.php a app/Console/Command/
 * y este script delega en `Console/cake PlaywrightSeed`.
 *
 * Fallback: INSERT mysqli con columnas configurables (ADAPTAR a tu schema).
 *
 * Variables: DB_*, PORTAL_TEST_USER, PORTAL_TEST_PASSWORD, PW_USER_TABLE,
 *            PW_USER_LOGIN_FIELD, PW_USER_PASSWORD_FIELD
 */
declare(strict_types=1);

$root = dirname(__DIR__, 2);
chdir($root);

$cakeBin = null;
foreach (['Console/cake', 'app/Console/cake'] as $candidate) {
    if (is_file($root . '/' . $candidate)) {
        $cakeBin = $root . '/' . $candidate;
        break;
    }
}

$shell = $root . '/app/Console/Command/PlaywrightSeedShell.php';
if ($cakeBin && is_file($shell)) {
    $cmd = escapeshellarg($cakeBin) . ' PlaywrightSeed';
    passthru($cmd, $code);
    exit($code);
}

fwrite(STDERR, "PlaywrightSeedShell no encontrado; usando fallback mysqli.\n");
fwrite(STDERR, "Para hashing correcto de Cake, copiá examples/PlaywrightSeedShell.php.\n");

$host = getenv('DB_HOST') ?: '127.0.0.1';
$port = (int) (getenv('DB_PORT') ?: 3306);
$name = getenv('DB_NAME') ?: 'cakephp_test';
$user = getenv('DB_USER') ?: 'root';
$pass = getenv('DB_PASS') !== false ? getenv('DB_PASS') : 'root';
$login = getenv('PORTAL_TEST_USER') ?: 'pw_user';
$password = getenv('PORTAL_TEST_PASSWORD') ?: 'Playwright123!';
$table = getenv('PW_USER_TABLE') ?: 'users';
$loginField = getenv('PW_USER_LOGIN_FIELD') ?: 'username';
$passField = getenv('PW_USER_PASSWORD_FIELD') ?: 'password';

$mysqli = @new mysqli($host, $user, $pass, $name, $port);
if ($mysqli->connect_errno) {
    fwrite(STDERR, "mysqli: {$mysqli->connect_error}\n");
    exit(1);
}
$mysqli->set_charset('utf8mb4');

// Fallback sin salt de Cake: solo útil si tu auth acepta el hash que generes vos.
// Mejor usá PlaywrightSeedShell.
$hash = md5($password);
$loginEsc = $mysqli->real_escape_string($login);
$hashEsc = $mysqli->real_escape_string($hash);
$tableEsc = str_replace('`', '``', $table);
$loginFieldEsc = str_replace('`', '``', $loginField);
$passFieldEsc = str_replace('`', '``', $passField);

$exists = $mysqli->query("SELECT id FROM `{$tableEsc}` WHERE `{$loginFieldEsc}` = '{$loginEsc}' LIMIT 1");
if ($exists && $exists->num_rows > 0) {
    $mysqli->query("UPDATE `{$tableEsc}` SET `{$passFieldEsc}` = '{$hashEsc}' WHERE `{$loginFieldEsc}` = '{$loginEsc}'");
    echo "Usuario e2e actualizado (fallback md5): {$login}\n";
} else {
    $ok = $mysqli->query(
        "INSERT INTO `{$tableEsc}` (`{$loginFieldEsc}`, `{$passFieldEsc}`) VALUES ('{$loginEsc}', '{$hashEsc}')"
    );
    if (!$ok) {
        fwrite(STDERR, "INSERT falló: {$mysqli->error}\n");
        fwrite(STDERR, "Adaptá tabla/columnas o instalá PlaywrightSeedShell.php\n");
        exit(1);
    }
    echo "Usuario e2e creado (fallback md5): {$login}\n";
}
