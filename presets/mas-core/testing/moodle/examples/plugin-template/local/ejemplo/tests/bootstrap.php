<?php
/**
 * Bootstrap de la suite aislada de local_ejemplo (sin Moodle core).
 *
 * Declarar advanced_testcase aquí hace que los *_test.php del plugin hereden las
 * aserciones reales de PHPUnit cuando corren sin core, y sigan funcionando sin cambios
 * cuando los ejecuta el PHPUnit de Moodle (donde advanced_testcase ya existe).
 *
 * Moodle ignora este archivo: no termina en _test.php y su init genera su propio phpunit.xml.
 *
 * @package local_ejemplo
 */
declare(strict_types=1);

defined('MOODLE_INTERNAL') || define('MOODLE_INTERNAL', true);

if (!class_exists('advanced_testcase')) {
    /**
     * Sustituto de \advanced_testcase cuando la suite corre sin core.
     */
    class advanced_testcase extends \PHPUnit\Framework\TestCase {
        protected function resetAfterTest(bool $reset = true): void {
        }
    }
}

// Sin el autoloader de Moodle hay que incluir a mano las clases puras que se prueban.
require_once __DIR__ . '/../classes/local/service/greeting_service.php';
