const mapElement = document.getElementById('user-map');
const mapStatus = document.getElementById('map-status');

if (mapElement && mapStatus) {
    if (!window.L) {
        mapStatus.textContent = 'The map library could not be loaded. Please try again later.';
    } else {
        const points = Array.isArray(window.matchaMapPoints)
            ? window.matchaMapPoints
            : [];
        const map = L.map(mapElement, {
            preferCanvas: true,
            scrollWheelZoom: false,
        }).setView([40.4168, -3.7038], 5);

        L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 19,
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
            referrerPolicy: 'no-referrer',
        }).addTo(map);

        const bounds = [];
        points.forEach((point) => {
            if (!Number.isFinite(point.latitude) || !Number.isFinite(point.longitude)) return;

            const marker = L.marker([point.latitude, point.longitude]).addTo(map);
            const popup = document.createElement('div');
            const profileLink = document.createElement('a');
            profileLink.href = point.profile_url;
            profileLink.className = 'font-medium text-green-800 underline';
            profileLink.textContent = point.first_name;
            popup.append(profileLink);

            if (point.city) {
                const city = document.createElement('p');
                city.className = 'mt-1 text-sm text-gray-600';
                city.textContent = point.city;
                popup.append(city);
            }

            marker.bindPopup(popup);
            bounds.push([point.latitude, point.longitude]);
        });

        if (bounds.length > 0) {
            map.fitBounds(bounds, { padding: [24, 24], maxZoom: 12 });
        }
        mapStatus.textContent = points.length
            ? `${points.length} compatible profile${points.length === 1 ? '' : 's'} opted in to approximate map sharing.`
            : 'No compatible profiles have opted in to map sharing yet.';
    }
}
