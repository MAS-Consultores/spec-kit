@local_ejemplo
Feature: local_ejemplo smoke
  In order to know the plugin installs correctly
  As an administrator
  I need to see it listed in the plugins overview

  # El tag @local_<nombre> es obligatorio: el job e2e ejecuta cada plugin con --tags="@local_<nombre>".

  Scenario: The plugin appears in the plugins overview
    Given I log in as "admin"
    When I navigate to "Plugins > Plugins overview" in site administration
    Then I should see "Ejemplo (plantilla de tests)"
