import pytest
from unittest.mock import Mock, patch, MagicMock
import sys
from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication
import requests

# Import the WeatherApp class
sys.path.insert(0, sys.path[0])
from main import WeatherApp


@pytest.fixture
def app(qtbot):
    """Fixture to create a WeatherApp instance for testing."""
    weather_app = WeatherApp()
    qtbot.addWidget(weather_app)
    return weather_app


@pytest.fixture
def sample_weather_data():
    """Sample weather API response data."""
    return {
        "cod": 200,
        "main": {
            "temp": 293.15,  # 20°C in Kelvin
            "feels_like": 292.0,
            "temp_min": 290.0,
            "temp_max": 295.0,
            "pressure": 1013,
            "humidity": 65
        },
        "weather": [
            {
                "id": 800,
                "main": "Clear",
                "description": "clear sky",
                "icon": "01d"
            }
        ],
        "name": "London",
        "sys": {
            "country": "GB"
        }
    }


class TestWeatherEmoji:
    """Tests for the get_weather_emoji method."""

    @pytest.mark.parametrize("weather_id,expected_emoji", [
        (200, "⛈️"),   # Thunderstorm
        (230, "⛈️"),   # Thunderstorm
        (300, "🌦️"),   # Drizzle
        (320, "🌦️"),   # Drizzle
        (500, "🌧️"),   # Rain
        (531, "🌧️"),   # Rain
        (600, "❄️"),   # Snow
        (622, "❄️"),   # Snow
        (701, "😶‍🌫️"),  # Atmosphere (mist)
        (741, "😶‍🌫️"),  # Atmosphere (fog)
        (781, "🌪️"),   # Tornado
        (800, "🌤️"),   # Clear
        (801, "☁️"),   # Clouds (few clouds)
        (804, "☁️"),   # Clouds (overcast)
    ])
    def test_get_weather_emoji(self, app, weather_id, expected_emoji):
        """Test emoji mapping for various weather IDs."""
        assert app.get_weather_emoji(weather_id) == expected_emoji

    def test_get_weather_emoji_edge_cases(self, app):
        """Test edge cases for weather emoji."""
        # Test boundaries
        assert app.get_weather_emoji(199) is None  # Before thunderstorm range
        assert app.get_weather_emoji(233) is None  # After thunderstorm range
        assert app.get_weather_emoji(299) is None  # Before drizzle range
        assert app.get_weather_emoji(322) is None  # After drizzle range
        assert app.get_weather_emoji(499) is None  # Before rain range
        assert app.get_weather_emoji(532) is None  # After rain range
        assert app.get_weather_emoji(599) is None  # Before snow range
        assert app.get_weather_emoji(623) is None  # After snow range
        assert app.get_weather_emoji(700) is None  # Before atmosphere range
        assert app.get_weather_emoji(742) is None  # After atmosphere range
        assert app.get_weather_emoji(780) is None  # Before tornado
        assert app.get_weather_emoji(782) is None  # After tornado
        assert app.get_weather_emoji(799) is None  # Before clear
        assert app.get_weather_emoji(805) is None  # After clouds


class TestDisplayWeather:
    """Tests for the display_weather method."""

    def test_display_weather_clear_sky(self, app, sample_weather_data):
        """Test displaying weather for clear sky condition."""
        sample_weather_data["weather"][0] = {
            "id": 800,
            "main": "Clear",
            "description": "clear sky"
        }

        app.display_weather(sample_weather_data)

        assert "20.0 Celsius" in app.temperature_label.text()
        assert app.emoji_label.text() == "🌤️"
        assert app.description_label.text() == "Clear sky"

    def test_display_weather_rain(self, app, sample_weather_data):
        """Test displaying weather for rain condition."""
        sample_weather_data["weather"][0] = {
            "id": 500,
            "main": "Rain",
            "description": "light rain"
        }
        sample_weather_data["main"]["temp"] = 283.15  # 10°C

        app.display_weather(sample_weather_data)

        assert "10.0 Celsius" in app.temperature_label.text()
        assert app.emoji_label.text() == "🌧️"
        assert app.description_label.text() == "Light rain"

    def test_display_weather_snow(self, app, sample_weather_data):
        """Test displaying weather for snow condition."""
        sample_weather_data["weather"][0] = {
            "id": 600,
            "main": "Snow",
            "description": "light snow"
        }
        sample_weather_data["main"]["temp"] = 273.15  # 0°C

        app.display_weather(sample_weather_data)

        assert "0.0 Celsius" in app.temperature_label.text()
        assert app.emoji_label.text() == "❄️"
        assert app.description_label.text() == "Light snow"

    def test_display_weather_negative_temp(self, app, sample_weather_data):
        """Test displaying weather with negative temperature."""
        sample_weather_data["main"]["temp"] = 263.15  # -10°C

        app.display_weather(sample_weather_data)

        assert "-10.0 Celsius" in app.temperature_label.text()

    def test_display_weather_description_capitalization(self, app, sample_weather_data):
        """Test that weather description is capitalized."""
        sample_weather_data["weather"][0]["description"] = "scattered clouds"

        app.display_weather(sample_weather_data)

        assert app.description_label.text() == "Scattered clouds"


class TestDisplayError:
    """Tests for the display_error method."""

    def test_display_error_sets_text(self, app):
        """Test that display_error sets the temperature label text."""
        error_msg = "Test error message"
        app.display_error(error_msg)

        assert app.temperature_label.text() == error_msg

    def test_display_error_clears_emoji(self, app):
        """Test that display_error clears the emoji label."""
        app.display_error("Test error")

        assert app.emoji_label.text() == ""

    def test_display_error_clears_description(self, app):
        """Test that display_error clears the description label."""
        app.display_error("Test error")

        assert app.description_label.text() == ""

    def test_display_error_sets_style(self, app):
        """Test that display_error sets the correct font size."""
        app.display_error("Test error")

        style = app.temperature_label.styleSheet()
        assert "font-size: 30px;" in style


class TestGetWeather:
    """Tests for the get_weather method."""

    @patch('main.requests.get')
    def test_get_weather_success(self, mock_get, app, sample_weather_data):
        """Test successful weather API call."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = sample_weather_data
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        app.city_input.setText("London")
        app.get_weather()

        mock_get.assert_called_once()
        assert "20.0 Celsius" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_404_city_not_found(self, mock_get, app):
        """Test get_weather with 404 city not found error."""
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError()
        mock_get.return_value = mock_response

        app.city_input.setText("NonexistentCity")
        app.get_weather()

        assert "City not found" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_401_unauthorized(self, mock_get, app):
        """Test get_weather with 401 unauthorized error."""
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError()
        mock_get.return_value = mock_response

        app.city_input.setText("London")
        app.get_weather()

        assert "Invalid API key" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_400_invalid_city(self, mock_get, app):
        """Test get_weather with 400 bad request error."""
        mock_response = Mock()
        mock_response.status_code = 400
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError()
        mock_get.return_value = mock_response

        app.city_input.setText("")
        app.get_weather()

        assert "Invalid city" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_500_internal_error(self, mock_get, app):
        """Test get_weather with 500 internal server error."""
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError()
        mock_get.return_value = mock_response

        app.city_input.setText("London")
        app.get_weather()

        assert "Internal Server Error" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_403_forbidden(self, mock_get, app):
        """Test get_weather with 403 forbidden error."""
        mock_response = Mock()
        mock_response.status_code = 403
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError()
        mock_get.return_value = mock_response

        app.city_input.setText("London")
        app.get_weather()

        assert "Access denied" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_502_bad_gateway(self, mock_get, app):
        """Test get_weather with 502 bad gateway error."""
        mock_response = Mock()
        mock_response.status_code = 502
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError()
        mock_get.return_value = mock_response

        app.city_input.setText("London")
        app.get_weather()

        assert "Bad Gateway" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_503_service_unavailable(self, mock_get, app):
        """Test get_weather with 503 service unavailable error."""
        mock_response = Mock()
        mock_response.status_code = 503
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError()
        mock_get.return_value = mock_response

        app.city_input.setText("London")
        app.get_weather()

        assert "Service Unavailable" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_504_gateway_timeout(self, mock_get, app):
        """Test get_weather with 504 gateway timeout error."""
        mock_response = Mock()
        mock_response.status_code = 504
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError()
        mock_get.return_value = mock_response

        app.city_input.setText("London")
        app.get_weather()

        assert "Gateway Timeout" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_generic_http_error(self, mock_get, app):
        """Test get_weather with generic HTTP error (unhandled status code)."""
        mock_response = Mock()
        mock_response.status_code = 418
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError()
        mock_get.return_value = mock_response

        app.city_input.setText("London")
        app.get_weather()

        assert "HTTP error" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_connection_error(self, mock_get, app):
        """Test get_weather with connection error."""
        mock_get.side_effect = requests.exceptions.ConnectionError()

        app.city_input.setText("London")
        app.get_weather()

        assert "Connection error" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_timeout(self, mock_get, app):
        """Test get_weather with timeout error."""
        mock_get.side_effect = requests.exceptions.Timeout()

        app.city_input.setText("London")
        app.get_weather()

        assert "Request timed out" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_too_many_redirects(self, mock_get, app):
        """Test get_weather with too many redirects error."""
        mock_get.side_effect = requests.exceptions.TooManyRedirects()

        app.city_input.setText("London")
        app.get_weather()

        assert "Too many redirects" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_url_construction(self, mock_get, app, sample_weather_data):
        """Test that the correct URL is constructed."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = sample_weather_data
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        city = "Paris"
        app.city_input.setText(city)
        app.get_weather()

        # Verify the URL was called with the correct city
        call_args = mock_get.call_args[0][0]
        assert city in call_args
        assert "openweathermap.org" in call_args

    @patch('main.requests.get')
    def test_get_weather_502_bad_gateway(self, mock_get, app):
        """Test get_weather with 502 bad gateway error."""
        mock_response = Mock()
        mock_response.status_code = 502
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError()
        mock_get.return_value = mock_response

        app.city_input.setText("London")
        app.get_weather()

        assert "Bad Gateway" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_503_service_unavailable(self, mock_get, app):
        """Test get_weather with 503 service unavailable error."""
        mock_response = Mock()
        mock_response.status_code = 503
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError()
        mock_get.return_value = mock_response

        app.city_input.setText("London")
        app.get_weather()

        assert "Service Unavailable" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_504_gateway_timeout(self, mock_get, app):
        """Test get_weather with 504 gateway timeout error."""
        mock_response = Mock()
        mock_response.status_code = 504
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError()
        mock_get.return_value = mock_response

        app.city_input.setText("London")
        app.get_weather()

        assert "Gateway Timeout" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_403_forbidden(self, mock_get, app):
        """Test get_weather with 403 forbidden error."""
        mock_response = Mock()
        mock_response.status_code = 403
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError()
        mock_get.return_value = mock_response

        app.city_input.setText("London")
        app.get_weather()

        assert "Access denied" in app.temperature_label.text()

    @patch('main.requests.get')
    def test_get_weather_request_exception(self, mock_get, app):
        """Test get_weather with generic request exception."""
        mock_get.side_effect = requests.exceptions.RequestException("Generic error")

        app.city_input.setText("London")
        app.get_weather()

        assert "An error occurred:" in app.temperature_label.text()


class TestUIComponents:
    """Tests for UI component initialization."""

    def test_app_initialization(self, app):
        """Test that the app initializes correctly."""
        assert app.windowTitle() == "Weather App"
        assert app.city_label is not None
        assert app.city_input is not None
        assert app.get_weather_button is not None
        assert app.temperature_label is not None
        assert app.emoji_label is not None
        assert app.description_label is not None

    def test_labels_alignment(self, app):
        """Test that labels are centered."""
        assert app.city_label.alignment() == Qt.AlignCenter
        assert app.city_input.alignment() == Qt.AlignCenter
        assert app.temperature_label.alignment() == Qt.AlignCenter
        assert app.emoji_label.alignment() == Qt.AlignCenter
        assert app.description_label.alignment() == Qt.AlignCenter

    def test_button_text(self, app):
        """Test button text is set correctly."""
        assert app.get_weather_button.text() == "Get Weather"

    def test_city_label_text(self, app):
        """Test city label text."""
        assert app.city_label.text() == "Enter city name: "

    def test_object_names(self, app):
        """Test that widget object names are set for styling."""
        assert app.city_label.objectName() == "city_label"
        assert app.city_input.objectName() == "city_input"
        assert app.get_weather_button.objectName() == "get_weather_button"
        assert app.temperature_label.objectName() == "temperature_label"
        assert app.emoji_label.objectName() == "emoji_label"
        assert app.description_label.objectName() == "description_label"

    def test_style_sheet_applied(self, app):
        """Test that style sheet is applied."""
        assert app.styleSheet() != ""
        assert "QLabel" in app.styleSheet()
        assert "QPushButton" in app.styleSheet()

    def test_button_click_connection(self, app):
        """Test that button click is connected to get_weather."""
        assert app.get_weather_button.receivers(app.get_weather_button.clicked) > 0


class TestCityInput:
    """Tests for city input functionality."""

    def test_set_city_input(self, app, qtbot):
        """Test setting text in city input."""
        test_text = "New York"
        qtbot.keyClicks(app.city_input, test_text)
        assert app.city_input.text() == test_text

    def test_clear_city_input(self, app):
        """Test clearing city input."""
        app.city_input.setText("London")
        app.city_input.clear()
        assert app.city_input.text() == ""