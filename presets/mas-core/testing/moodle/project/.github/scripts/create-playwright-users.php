<?php
// Usuarios y datos desechables para la suite Playwright. Idempotente: se puede relanzar.
//
// Uso (tras admin/cli/install_database.php):
//   MOODLE_DIR=... MOODLE_PUBLIC_DIR=... PORTAL_TEST_PASSWORD=... php .github/scripts/create-playwright-users.php
//
// Qué crea:
//   - Los usuarios de $accounts (contraseña = PORTAL_TEST_PASSWORD). Con 'role' se asigna ese rol
//     en el contexto de sistema (p. ej. 'manager').
//   - Una categoría y un curso de prueba, con pw_student matriculado (ver project_seed()).
//
// Adapta $accounts y project_seed() a lo que tu suite e2e necesite. Mantén los usernames
// sincronizados con e2e/tests/auth.spec.ts.

define('CLI_SCRIPT', true);

$publicdir = getenv('MOODLE_PUBLIC_DIR');
$moodledir = getenv('MOODLE_DIR');
$config = $moodledir && is_file($moodledir . '/config.php')
    ? $moodledir . '/config.php'
    : ($publicdir ? $publicdir . '/config.php' : '');
if (!$publicdir || !$config || !is_file($config)) {
    fwrite(STDERR, "MOODLE_DIR y MOODLE_PUBLIC_DIR deben apuntar al Moodle instalado.\n");
    exit(1);
}

require_once $config;
require_once $CFG->dirroot . '/user/lib.php';
require_once $CFG->dirroot . '/course/lib.php';
require_once $CFG->libdir . '/enrollib.php';

$password = getenv('PORTAL_TEST_PASSWORD') ?: 'Playwright123!';

// username => datos. 'role' es el shortname de un rol a asignar en el contexto de sistema (o null).
$accounts = [
    'pw_student' => ['firstname' => 'Student', 'role' => null],
    'pw_manager' => ['firstname' => 'Manager', 'role' => 'manager'],
];

/**
 * Crea el usuario una sola vez; en reejecuciones devuelve el existente.
 */
function pw_ensure_user(string $username, string $password, string $firstname): stdClass {
    global $DB;

    $existing = $DB->get_record('user', ['username' => $username, 'mnethostid' => 1]);
    if ($existing) {
        return $existing;
    }

    $user = (object) [
        'auth' => 'manual',
        'confirmed' => 1,
        'mnethostid' => 1,
        'username' => $username,
        'password' => $password,
        'firstname' => $firstname,
        'lastname' => 'Playwright',
        'email' => $username . '@example.invalid',
    ];
    $user->id = user_create_user($user, true, false);
    return $DB->get_record('user', ['id' => $user->id], '*', MUST_EXIST);
}

/**
 * Asigna un rol en el contexto de sistema si aún no lo tiene.
 */
function pw_ensure_system_role(stdClass $user, string $roleshortname): void {
    global $DB;

    $role = $DB->get_record('role', ['shortname' => $roleshortname], '*', MUST_EXIST);
    $context = context_system::instance();
    if (!$DB->record_exists('role_assignments', ['roleid' => $role->id, 'userid' => $user->id, 'contextid' => $context->id])) {
        role_assign((int) $role->id, (int) $user->id, $context->id);
    }
}

/**
 * Datos de dominio que los specs e2e dan por existentes. Edita libremente.
 *
 * @param array<string, stdClass> $users usuarios creados, indexados por username
 */
function project_seed(array $users): void {
    global $DB, $USER;

    // Varias APIs de curso requieren un usuario en sesión.
    $USER = get_admin();
    \core\session\manager::set_user($USER);

    $category = $DB->get_record('course_categories', ['idnumber' => 'PW_CAT']);
    if (!$category) {
        $category = core_course_category::create([
            'name' => 'Playwright',
            'idnumber' => 'PW_CAT',
            'parent' => 0,
        ]);
    }

    $course = $DB->get_record('course', ['shortname' => 'PW101']);
    if (!$course) {
        $course = create_course((object) [
            'fullname' => 'Curso Playwright 101',
            'shortname' => 'PW101',
            'category' => $category->id,
            'visible' => 1,
        ]);
    }

    if (isset($users['pw_student'])) {
        $studentrole = $DB->get_record('role', ['shortname' => 'student'], '*', MUST_EXIST);
        enrol_try_internal_enrol((int) $course->id, (int) $users['pw_student']->id, (int) $studentrole->id);
    }
}

$created = [];
foreach ($accounts as $username => $data) {
    $user = pw_ensure_user($username, $password, $data['firstname']);
    if (!empty($data['role'])) {
        pw_ensure_system_role($user, $data['role']);
    }
    $created[$username] = $user;
}

project_seed($created);

fwrite(STDOUT, "Usuarios Playwright listos: " . implode(', ', array_keys($created)) . "\n");
