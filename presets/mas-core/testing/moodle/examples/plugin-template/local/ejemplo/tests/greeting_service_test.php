<?php
/**
 * Test UNITARIO del plugin: lógica pura, corre aislado (job unitarios) y también bajo
 * el PHPUnit de Moodle (job integración) sin cambios.
 *
 * @package local_ejemplo
 */
namespace local_ejemplo;

defined('MOODLE_INTERNAL') || define('MOODLE_INTERNAL', true);

// Cuando corre bajo Moodle, el autoloader resuelve la clase; aislado la carga bootstrap.php.
require_once(__DIR__ . '/../classes/local/service/greeting_service.php');

use local_ejemplo\local\service\greeting_service;

// PHPUnit 10+ exige que la clase se llame como el archivo (greeting_service_test).
final class greeting_service_test extends \advanced_testcase {

    public function test_greets_by_name(): void {
        $service = new greeting_service();
        $this->assertSame('Hola, Ana', $service->greet('  Ana '));
    }

    public function test_empty_name_falls_back(): void {
        $service = new greeting_service();
        $this->assertSame('Hola', $service->greet(''));
    }

    public function test_long_names_are_truncated(): void {
        $service = new greeting_service();
        $greeting = $service->greet(str_repeat('a', 100));
        $this->assertSame(greeting_service::MAX_LENGTH, mb_strlen($greeting));
        $this->assertStringStartsWith('Hola, aaa', $greeting);
        $this->assertStringEndsWith('…', $greeting);
    }
}
