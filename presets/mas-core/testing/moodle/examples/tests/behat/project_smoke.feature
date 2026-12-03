@project
Feature: Project smoke
  In order to detect broken routes before deployment
  As a site maintainer
  I need login enforcement and the admin area to render

  # El tag @project debe coincidir con PROJECT_BEHAT_TAG del workflow.
  # Estas features se montan en CI dentro de local_<PROJECT_BEHAT_COMPONENT>/tests/behat.
  # Cambia las rutas por las de tu app propia (p. ej. /miportal/index.php).
  # "the url should match" no existe en Moodle 3.11: en moodle3 usa "I should see" sobre la página de login.

  Scenario: An anonymous visitor is sent to Moodle login
    When I visit "/my/"
    Then the url should match "/login/index\.php"

  Scenario Outline: Anonymous visitors cannot open protected routes
    When I visit "<route>"
    Then the url should match "/login/index\.php"

    Examples:
      | route                 |
      | /my/                  |
      | /user/profile.php     |
      | /admin/index.php      |

  Scenario: A site administrator opens the administration area
    Given I log in as "admin"
    When I visit "/admin/search.php"
    Then I should see "Site administration"
