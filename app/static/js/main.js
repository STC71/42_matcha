console.log('Matcha loaded 🍵');

const gpsButton = document.getElementById('use-gps-location');
const manualButton = document.getElementById('use-manual-location');
const latitudeInput = document.getElementById('profile-latitude');
const longitudeInput = document.getElementById('profile-longitude');
const locationSourceInput = document.getElementById('profile-location-source');
const locationStatus = document.getElementById('location-status');

if (gpsButton && manualButton && latitudeInput && longitudeInput
    && locationSourceInput && locationStatus) {
    gpsButton.addEventListener('click', () => {
        if (!navigator.geolocation) {
            locationStatus.textContent =
                'GPS is unavailable in this browser. Enter a city or neighborhood instead.';
            return;
        }

        gpsButton.disabled = true;
        locationStatus.textContent = 'Requesting your location…';
        navigator.geolocation.getCurrentPosition(
            ({ coords }) => {
                latitudeInput.value = coords.latitude.toFixed(6);
                longitudeInput.value = coords.longitude.toFixed(6);
                locationSourceInput.value = 'gps';
                gpsButton.disabled = false;
                locationStatus.textContent =
                    'GPS location captured. Save the profile to apply it.';
            },
            (error) => {
                gpsButton.disabled = false;
                if (error.code === error.PERMISSION_DENIED) {
                    locationStatus.textContent =
                        'Location permission was denied. Enter a city or neighborhood instead.';
                } else if (error.code === error.TIMEOUT) {
                    locationStatus.textContent =
                        'Location request timed out. Try again or enter a city or neighborhood.';
                } else {
                    locationStatus.textContent =
                        'Unable to determine your location. Enter a city or neighborhood instead.';
                }
            },
            { enableHighAccuracy: true, timeout: 15000, maximumAge: 0 }
        );
    });

    manualButton.addEventListener('click', () => {
        latitudeInput.value = '';
        longitudeInput.value = '';
        locationSourceInput.value = 'manual';
        locationStatus.textContent =
            'Manual location selected. Enter a city or neighborhood above and save.';
    });
}
