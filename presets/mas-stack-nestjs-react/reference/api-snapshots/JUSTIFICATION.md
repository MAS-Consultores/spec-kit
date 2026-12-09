# API pública

Un cambio de exports en un `index.ts` actualiza el snapshot y deja aquí el archivo y el motivo.

- `apps/api/src/modules/auth/index.ts`: exporta `AllowRestrictedSession()`. Una sesión restringida (cambio de contraseña obligatorio) solo entra a los handlers marcados; los guards leen metadata, nunca la URL.
- `apps/api/src/modules/errors/index.ts`: snapshot inicial del módulo `errors` (`ErrorsModule`, tipo `ErrorBody`); faltaba y cada proyecto lo tenía que crear en su primer PR.
