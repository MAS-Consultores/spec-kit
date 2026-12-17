<?php
namespace local_ejemplo\local\service;

/**
 * Servicio de ejemplo SIN dependencias de Moodle.
 *
 * Mantener la lógica pura en clases así permite probarla en la capa unitaria aislada
 * (tests/phpunit.xml del plugin) sin arrancar el core. Lo que toque $DB va a un
 * repository y su comportamiento se prueba en Behat o Playwright.
 */
final class greeting_service {
    public const MAX_LENGTH = 40;

    public function greet(string $name): string {
        $name = trim($name);
        if ($name === '') {
            return 'Hola';
        }
        $greeting = 'Hola, ' . $name;
        if (strlen($greeting) > self::MAX_LENGTH) {
            $greeting = substr($greeting, 0, self::MAX_LENGTH - 1) . '…';
        }
        return $greeting;
    }
}
