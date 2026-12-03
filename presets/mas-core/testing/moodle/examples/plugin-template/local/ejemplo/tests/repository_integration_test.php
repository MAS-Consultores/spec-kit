<?php
// This file is part of Moodle - http://moodle.org/
/**
 * Test de INTEGRACIÓN del plugin: necesita core + BD. Solo lo ejecuta el job "integración"
 * (tests/phpunit.xml del plugin lo excluye explícitamente).
 *
 * @package local_ejemplo
 */

namespace local_ejemplo;

// PHPUnit 10+ exige que la clase se llame como el archivo (repository_integration_test).
final class repository_integration_test extends \advanced_testcase {

    protected function setUp(): void {
        parent::setUp();
        $this->resetAfterTest();
    }

    public function test_plugin_is_installed(): void {
        $this->assertNotNull(\core_plugin_manager::instance()->get_plugin_info('local_ejemplo'));
    }

    public function test_config_roundtrip(): void {
        set_config('example_setting', 'valor', 'local_ejemplo');
        $this->assertSame('valor', get_config('local_ejemplo', 'example_setting'));
    }

    public function test_generator_user_visible_to_plugin_code(): void {
        global $DB;

        $user = $this->getDataGenerator()->create_user(['username' => 'ejemplo_user']);
        $this->assertTrue($DB->record_exists('user', ['id' => $user->id]));
    }
}
