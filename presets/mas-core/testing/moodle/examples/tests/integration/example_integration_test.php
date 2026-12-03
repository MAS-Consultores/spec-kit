<?php
// This file is part of Moodle - http://moodle.org/
/**
 * Ejemplo de test de INTEGRACIÓN: corre con el PHPUnit de Moodle (core + BD de test).
 *
 * Reglas:
 *  - Nombre *_integration_test.php (el job integración lo ejecuta; tests/phpunit.xml lo excluye).
 *  - Extiende \advanced_testcase y llama $this->resetAfterTest() si escribes en BD.
 *  - Usa $this->getDataGenerator() para usuarios, cursos, categorías, matrículas, etc.
 *  - Para código propio fuera de componentes (app en public/<miapp>) resuélvelo desde $CFG->dirroot:
 *      require_once($CFG->dirroot . '/public/miapp/lib.php');   // Moodle 5.x
 *
 * Ejecutar en local (una vez hecho init):
 *   php public/admin/tool/phpunit/cli/init.php
 *   vendor/bin/phpunit -c phpunit.xml --test-suffix=_test.php tests/integration
 */
final class example_integration_test extends advanced_testcase {

    protected function setUp(): void {
        parent::setUp();
        $this->resetAfterTest();
    }

    public function test_generator_creates_user_and_enrolment(): void {
        global $DB;

        $generator = $this->getDataGenerator();
        $course = $generator->create_course(['shortname' => 'INT101']);
        $user = $generator->create_user(['username' => 'int_student']);
        $generator->enrol_user($user->id, $course->id, 'student');

        $this->assertTrue($DB->record_exists('user', ['username' => 'int_student']));
        $this->assertTrue(is_enrolled(context_course::instance($course->id), $user));
    }

    public function test_site_admin_capability(): void {
        $admin = get_admin();
        $this->setUser($admin);

        $this->assertTrue(has_capability('moodle/site:config', context_system::instance()));
    }

    public function test_anonymous_has_no_site_config(): void {
        $this->setUser(0);

        $this->assertFalse(has_capability('moodle/site:config', context_system::instance()));
    }
}
