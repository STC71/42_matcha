const gpsButton = document.getElementById('use-gps-location');
const manualButton = document.getElementById('use-manual-location');
const latitudeInput = document.getElementById('profile-latitude');
const longitudeInput = document.getElementById('profile-longitude');
const locationSourceInput = document.getElementById('profile-location-source');
const locationStatus = document.getElementById('location-status');
const mapLocationConsent = document.getElementById('share-location-on-map');

if (gpsButton && manualButton && latitudeInput && longitudeInput
    && locationSourceInput && locationStatus && mapLocationConsent) {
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
                mapLocationConsent.disabled = false;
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
        mapLocationConsent.checked = false;
        mapLocationConsent.disabled = true;
        locationStatus.textContent =
            'Manual location selected. Enter a city or neighborhood above and save.';
    });
}

const photoUploadForm = document.getElementById('photo-upload-form');
const photoInput = document.getElementById('profile-photo-input');
const photoDropZone = document.getElementById('photo-drop-zone');
const photoEditor = document.getElementById('photo-editor');
const photoPreview = document.getElementById('photo-preview');
const photoStatus = document.getElementById('photo-upload-status');
const rotatePhotoButton = document.getElementById('rotate-photo');
const photoFilter = document.getElementById('photo-filter');
const uploadPhotoButton = document.getElementById('upload-photo-button');

if (photoUploadForm && photoInput && photoDropZone && photoEditor && photoPreview
    && photoStatus && rotatePhotoButton && photoFilter && uploadPhotoButton) {
    let selectedPhoto = null;
    let previewUrl = null;
    let rotation = 0;
    let isSubmittingEditedPhoto = false;

    function updatePreview() {
        photoPreview.style.transform = `rotate(${rotation}deg)`;
        photoPreview.style.filter = photoFilter.value;
    }

    function choosePhoto(file) {
        if (!file || !file.type.startsWith('image/')) {
            photoStatus.textContent = 'Choose a valid image file.';
            photoInput.value = '';
            selectedPhoto = null;
            photoEditor.classList.add('hidden');
            photoEditor.classList.remove('flex');
            return;
        }

        if (previewUrl) URL.revokeObjectURL(previewUrl);
        selectedPhoto = file;
        previewUrl = URL.createObjectURL(file);
        photoPreview.src = previewUrl;
        rotation = 0;
        photoFilter.value = 'none';
        photoStatus.textContent = `Selected: ${file.name}`;
        photoEditor.classList.remove('hidden');
        photoEditor.classList.add('flex');
        updatePreview();
    }

    photoInput.addEventListener('change', () => choosePhoto(photoInput.files[0]));
    photoDropZone.addEventListener('dragover', (event) => {
        event.preventDefault();
        photoDropZone.classList.add('border-matcha-500', 'bg-matcha-50');
    });
    photoDropZone.addEventListener('dragleave', () => {
        photoDropZone.classList.remove('border-matcha-500', 'bg-matcha-50');
    });
    photoDropZone.addEventListener('drop', (event) => {
        event.preventDefault();
        photoDropZone.classList.remove('border-matcha-500', 'bg-matcha-50');
        const [file] = event.dataTransfer.files;
        if (!file) return;
        const transfer = new DataTransfer();
        transfer.items.add(file);
        photoInput.files = transfer.files;
        choosePhoto(file);
    });
    photoDropZone.addEventListener('keydown', (event) => {
        if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault();
            photoInput.click();
        }
    });
    rotatePhotoButton.addEventListener('click', () => {
        rotation = (rotation + 90) % 360;
        updatePreview();
    });
    photoFilter.addEventListener('change', updatePreview);

    photoUploadForm.addEventListener('submit', async (event) => {
        if (isSubmittingEditedPhoto) return;
        event.preventDefault();
        if (!selectedPhoto) {
            photoStatus.textContent = 'Choose a photo before uploading.';
            return;
        }

        const image = new Image();
        image.src = previewUrl;
        uploadPhotoButton.disabled = true;
        photoStatus.textContent = 'Preparing your edited photo…';

        try {
            await image.decode();
            if (image.naturalWidth * image.naturalHeight > 25000000) {
                throw new Error('This image is too large to edit in the browser.');
            }

            const sideways = rotation % 180 !== 0;
            const canvas = document.createElement('canvas');
            canvas.width = sideways ? image.naturalHeight : image.naturalWidth;
            canvas.height = sideways ? image.naturalWidth : image.naturalHeight;
            const context = canvas.getContext('2d');
            if (!context) throw new Error('Photo editing is unavailable in this browser.');

            context.filter = photoFilter.value;
            context.translate(canvas.width / 2, canvas.height / 2);
            context.rotate((rotation * Math.PI) / 180);
            context.drawImage(
                image,
                -image.naturalWidth / 2,
                -image.naturalHeight / 2
            );

            const outputType = selectedPhoto.type === 'image/png'
                ? 'image/png'
                : 'image/jpeg';
            const editedBlob = await new Promise((resolve) => {
                canvas.toBlob(resolve, outputType, 0.9);
            });
            if (!editedBlob) throw new Error('Could not prepare the edited photo.');

            const baseName = selectedPhoto.name.replace(/\.[^.]+$/, '') || 'profile-photo';
            const extension = outputType === 'image/png' ? 'png' : 'jpg';
            const transfer = new DataTransfer();
            transfer.items.add(new File([editedBlob], `${baseName}.${extension}`, {
                type: outputType,
            }));
            photoInput.files = transfer.files;
            isSubmittingEditedPhoto = true;
            photoUploadForm.requestSubmit();
        } catch (error) {
            photoStatus.textContent = error.message || 'Could not prepare the photo.';
            uploadPhotoButton.disabled = false;
        }
    });
}

const notificationCount = document.getElementById('notification-count');
const messageCount = document.getElementById('message-count');

const primaryNavigation = document.querySelector('[data-primary-navigation]');
if (primaryNavigation) {
    const menus = Array.from(primaryNavigation.querySelectorAll('details[data-nav-menu]'));
    menus.forEach((menu) => {
        menu.addEventListener('toggle', () => {
            if (menu.open) {
                menus.forEach((otherMenu) => {
                    if (otherMenu !== menu) otherMenu.open = false;
                });
            }
        });
    });

    document.addEventListener('click', (event) => {
        if (!primaryNavigation.contains(event.target)) {
            menus.forEach((menu) => {
                menu.open = false;
            });
        }
    });

    primaryNavigation.addEventListener('keydown', (event) => {
        if (event.key !== 'Escape') return;
        const openMenu = menus.find((menu) => menu.open);
        if (!openMenu) return;
        openMenu.open = false;
        openMenu.querySelector('summary')?.focus();
    });
}

const profileTagsInput = document.querySelector('[data-profile-tags]');
if (profileTagsInput) {
    document.querySelectorAll('[data-tag-suggestion]').forEach((button) => {
        button.addEventListener('click', () => {
            const tag = button.dataset.tag?.trim();
            if (!tag) return;

            const tags = profileTagsInput.value
                .split(',')
                .map((value) => value.trim().replace(/^#/, ''))
                .filter(Boolean);
            if (tags.some((value) => value.toLocaleLowerCase() === tag.toLocaleLowerCase())) {
                profileTagsInput.focus();
                return;
            }

            tags.push(`#${tag}`);
            profileTagsInput.value = tags.join(', ');
            profileTagsInput.focus();
        });
    });
}

function showCount(element, count, label) {
    if (!element) return;
    element.textContent = count > 99 ? '99+' : String(count);
    element.title = `${count} unread ${label}`;
    element.classList.toggle('hidden', count < 1);
}

function loadCount(element, url, label) {
    if (!element) return Promise.resolve();
    return fetch(url, { credentials: 'same-origin' })
        .then((response) => {
            if (!response.ok) throw new Error(`Unable to load ${label}.`);
            return response.json();
        })
        .then(({ count }) => showCount(element, count, label))
        .catch(() => {
            element.textContent = '!';
            element.title = `Could not load ${label}.`;
            element.classList.remove('hidden');
        });
}

if (notificationCount || messageCount) {
    loadCount(notificationCount, '/api/notifications/unread-count', 'notifications');
    loadCount(messageCount, '/api/messages/unread-count', 'messages');

    if (window.io) {
        window.matchaSocket = window.io();
        window.matchaSocket.on('notification', (notification) => {
            if (notificationCount) {
                const current = Number.parseInt(notificationCount.textContent, 10) || 0;
                showCount(notificationCount, current + 1, 'notifications');
            }
            if (notification.type === 'message') {
                loadCount(messageCount, '/api/messages/unread-count', 'messages');
            }
        });
    }
}
