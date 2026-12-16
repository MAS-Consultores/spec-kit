<?php
/**
 * Usuario desechable para Playwright. Idempotente.
 *
 * Uso (tras migrate):
 *   PORTAL_TEST_EMAIL=... PORTAL_TEST_PASSWORD=... php .github/scripts/create-playwright-users.php
 *
 * Adapta el modelo / campos a tu app (Breeze, Jetstream, Fortify, etc.).
 */
declare(strict_types=1);

$root = dirname(__DIR__, 2);
require $root . '/vendor/autoload.php';
$app = require $root . '/bootstrap/app.php';
$kernel = $app->make(Illuminate\Contracts\Console\Kernel::class);
$kernel->bootstrap();

use App\Models\User;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Facades\Schema;

$email = getenv('PORTAL_TEST_EMAIL') ?: 'pw_user@example.test';
$password = getenv('PORTAL_TEST_PASSWORD') ?: 'Playwright123!';
$name = getenv('PORTAL_TEST_NAME') ?: 'Playwright User';

if (!class_exists(User::class)) {
    fwrite(STDERR, "No existe App\\Models\\User. Adaptá create-playwright-users.php a tu modelo.\n");
    exit(1);
}

$attrs = [
    'name' => $name,
    'password' => Hash::make($password),
];

$user = User::query()->firstOrCreate(['email' => $email], $attrs);

if (Schema::hasColumn($user->getTable(), 'email_verified_at') && empty($user->email_verified_at)) {
    $user->forceFill(['email_verified_at' => now()])->save();
}

// Si el password pudo haber cambiado en re-runs, lo sincronizamos.
if (!Hash::check($password, $user->password)) {
    $user->forceFill(['password' => Hash::make($password)])->save();
}

echo "Usuario e2e listo: {$user->email} (id={$user->id})\n";
