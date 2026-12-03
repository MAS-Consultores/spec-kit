<?php
// Arma un phpunit.integration.xml al lado del phpunit.xml de Moodle.
//
// PHPUnit 11 solo ejecuta tests listados en <testsuites> y, por defecto, solo
// archivos *Test.php. Los de Moodle se llaman *_test.php y tests/integration no
// es un componente, así que init.php no los incluye. Listarlos con <file> evita
// el filtro de sufijo y el de ruta de la CLI (--testsuite a secas da 0 casos).
//
// Uso: PHPUNIT_CONFIG=... MOODLE_DIR=... php register-integration-suite.php
// Salida: <directorio de PHPUNIT_CONFIG>/phpunit.integration.xml

$config = getenv('PHPUNIT_CONFIG') ?: '';
$moodle = getenv('MOODLE_DIR') ?: '';
if ($config === '' || !is_file($config)) {
    fwrite(STDERR, "PHPUNIT_CONFIG no apunta a un phpunit.xml\n");
    exit(1);
}
$dir = realpath($moodle . '/tests/integration');
if ($dir === false) {
    fwrite(STDERR, "No existe {$moodle}/tests/integration\n");
    exit(1);
}

$files = glob($dir . '/*_test.php') ?: [];
sort($files);
if ($files === []) {
    fwrite(STDERR, "No hay *_test.php en {$dir}\n");
    exit(1);
}

$items = '';
foreach ($files as $file) {
    $path = str_replace('\\', '/', $file);
    $items .= '      <file>' . htmlspecialchars($path, ENT_XML1) . "</file>\n";
}
$suite = "  <testsuites>\n    <testsuite name=\"project_integration_testsuite\">\n{$items}    </testsuite>\n  </testsuites>";

$xml = file_get_contents($config);
$start = strpos($xml, '<testsuites>');
$end = strpos($xml, '</testsuites>');
if ($start === false || $end === false || $end < $start) {
    fwrite(STDERR, "{$config} no tiene un bloque <testsuites>\n");
    exit(1);
}
$end += strlen('</testsuites>');
$xml = substr($xml, 0, $start) . $suite . substr($xml, $end);

$out = dirname($config) . '/phpunit.integration.xml';
if (file_put_contents($out, $xml) === false) {
    fwrite(STDERR, "No se pudo escribir {$out}\n");
    exit(1);
}

fwrite(STDOUT, 'phpunit.integration.xml con ' . count($files) . " archivos: {$out}\n");
