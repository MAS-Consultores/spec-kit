<?php
/**
 * Bootstrap de la suite unitaria aislada del proyecto (tests/phpunit.xml).
 *
 * NO arranca Moodle: solo define lo mínimo para poder incluir helpers PHP puros del
 * proyecto y que las clases de test puedan extender `advanced_testcase` como en Moodle.
 * El kit no corre el PHPUnit del core: lo que necesita BD o capabilities va en Behat o
 * Playwright.
 */
declare(strict_types=1);

if (!defined('MOODLE_INTERNAL')) {
    define('MOODLE_INTERNAL', true);
}

// Raíz del repo y docroot (public/ en Moodle 5.x).
if (!defined('PROJECT_ROOT')) {
    define('PROJECT_ROOT', dirname(__DIR__));
}
if (!defined('PROJECT_PUBLIC')) {
    define('PROJECT_PUBLIC', PROJECT_ROOT . DIRECTORY_SEPARATOR . 'public');
}

if (!class_exists('advanced_testcase', false)) {
    /**
     * Sustituto de \advanced_testcase cuando no hay core: hereda las aserciones reales de PHPUnit.
     */
    class advanced_testcase extends \PHPUnit\Framework\TestCase {
        /** Con core existe de verdad; aquí es un no-op para que el test compile sin Moodle. */
        protected function resetAfterTest(bool $reset = true): void {
        }
    }
}

/**
 * Incluye un archivo PHP del docroot si existe (helpers puros, sin dependencias de core).
 *
 *   project_tests_require('local/miplugin/lib_helpers.php');
 *   project_tests_require('miportal/includes/format.php');
 */
function project_tests_require(string $relative): void {
    $path = PROJECT_PUBLIC . '/' . ltrim($relative, '/');
    if (is_readable($path)) {
        require_once $path;
    }
}
