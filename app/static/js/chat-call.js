const callPanel = document.getElementById('call-panel');
const callStatus = document.getElementById('call-status');
const startAudioCall = document.getElementById('start-audio-call');
const startVideoCall = document.getElementById('start-video-call');
const acceptCall = document.getElementById('accept-call');
const declineCall = document.getElementById('decline-call');
const hangupCall = document.getElementById('hangup-call');
const callMedia = document.getElementById('call-media');
const localVideo = document.getElementById('local-video');
const remoteVideo = document.getElementById('remote-video');
const remoteAudio = document.getElementById('remote-audio');

if (callPanel && callStatus && startAudioCall && startVideoCall && acceptCall
    && declineCall && hangupCall && callMedia && localVideo && remoteVideo
    && remoteAudio) {
    const conversationId = Number(callPanel.dataset.conversationId);
    const currentUserId = Number(callPanel.dataset.currentUserId);
    const socket = window.matchaSocket || (window.io && window.io());
    let peerConnection = null;
    let localStream = null;
    let pendingOffer = null;
    let pendingCandidates = [];

    function show(element, visible) {
        element.classList.toggle('hidden', !visible);
    }

    function updateControls(active, incoming = false) {
        show(startAudioCall, !active && !incoming);
        show(startVideoCall, !active && !incoming);
        show(acceptCall, incoming);
        show(declineCall, incoming);
        show(hangupCall, active);
    }

    function sendSignal(kind, payload = {}) {
        socket.emit('webrtc_signal', {
            conversation_id: conversationId,
            kind,
            payload,
        });
    }

    function stopCall(sendHangup = false) {
        if (sendHangup && (peerConnection || pendingOffer)) {
            sendSignal('hangup');
        }
        if (peerConnection) {
            peerConnection.onicecandidate = null;
            peerConnection.ontrack = null;
            peerConnection.close();
            peerConnection = null;
        }
        if (localStream) {
            localStream.getTracks().forEach((track) => track.stop());
            localStream = null;
        }
        localVideo.srcObject = null;
        remoteVideo.srcObject = null;
        remoteAudio.srcObject = null;
        pendingOffer = null;
        pendingCandidates = [];
        show(callMedia, false);
        show(localVideo, false);
        show(remoteVideo, false);
        updateControls(false);
    }

    async function acquireMedia(mode) {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            throw new Error('This browser does not support camera or microphone access.');
        }
        return navigator.mediaDevices.getUserMedia({
            audio: true,
            video: mode === 'video',
        });
    }

    function mediaErrorMessage(error, mode) {
        if (error.name === 'NotFoundError') {
            return mode === 'video'
                ? 'No camera or microphone was found. Try an audio call if a microphone is available.'
                : 'No microphone was found.';
        }
        if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') {
            return 'Camera or microphone permission was denied. Allow access in your browser and try again.';
        }
        if (error.name === 'NotReadableError') {
            return 'The camera or microphone is unavailable or already in use.';
        }
        return error.message || 'Could not start the call.';
    }

    function createPeerConnection(mode) {
        peerConnection = new RTCPeerConnection({
            iceServers: window.matchaRtcIceServers,
        });
        peerConnection.onicecandidate = ({ candidate }) => {
            if (candidate) sendSignal('ice', candidate.toJSON());
        };
        peerConnection.ontrack = ({ streams }) => {
            const [stream] = streams;
            if (!stream) return;
            show(callMedia, true);
            if (stream.getVideoTracks().length > 0) {
                remoteVideo.srcObject = stream;
                show(remoteVideo, true);
                remoteAudio.srcObject = null;
                remoteVideo.play().catch(() => {
                    callStatus.textContent = 'Use the video controls to start playback.';
                });
            } else {
                remoteAudio.srcObject = stream;
                remoteAudio.play().catch(() => {
                    callStatus.textContent = 'Allow audio playback in your browser to continue.';
                });
            }
        };
        peerConnection.onconnectionstatechange = () => {
            if (peerConnection && peerConnection.connectionState === 'connected') {
                callStatus.textContent = 'Call connected.';
            } else if (peerConnection && peerConnection.connectionState === 'failed') {
                callStatus.textContent =
                    'Could not connect. Configure a reachable STUN/TURN server and try again.';
            }
        };
        localStream.getTracks().forEach((track) => {
            peerConnection.addTrack(track, localStream);
        });
        show(callMedia, true);
        show(localVideo, mode === 'video');
        if (mode === 'video') localVideo.srcObject = localStream;
    }

    async function addPendingCandidates() {
        const candidates = pendingCandidates;
        pendingCandidates = [];
        for (const candidate of candidates) {
            await peerConnection.addIceCandidate(candidate);
        }
    }

    async function startCall(mode) {
        if (!socket || !socket.connected) {
            callStatus.textContent = 'Chat connection is unavailable. Reconnect and try again.';
            return;
        }
        if (peerConnection || pendingOffer) return;

        callStatus.textContent = 'Requesting camera and microphone permission…';
        try {
            localStream = await acquireMedia(mode);
            createPeerConnection(mode);
            updateControls(true);
            const offer = await peerConnection.createOffer();
            await peerConnection.setLocalDescription(offer);
            sendSignal('offer', {
                type: offer.type,
                sdp: offer.sdp,
                media: mode,
            });
            callStatus.textContent = `Calling with ${mode}…`;
        } catch (error) {
            stopCall();
            callStatus.textContent = mediaErrorMessage(error, mode);
        }
    }

    async function answerCall() {
        if (!pendingOffer) return;
        const offer = pendingOffer;
        updateControls(true);
        callStatus.textContent = 'Requesting camera and microphone permission…';
        try {
            localStream = await acquireMedia(offer.media);
            createPeerConnection(offer.media);
            await peerConnection.setRemoteDescription({
                type: offer.type,
                sdp: offer.sdp,
            });
            await addPendingCandidates();
            const answer = await peerConnection.createAnswer();
            await peerConnection.setLocalDescription(answer);
            sendSignal('answer', {
                type: answer.type,
                sdp: answer.sdp,
                media: offer.media,
            });
            pendingOffer = null;
            callStatus.textContent = 'Connecting call…';
        } catch (error) {
            stopCall(true);
            callStatus.textContent = mediaErrorMessage(error, offer.media);
        }
    }

    async function handleSignal(signal) {
        if (signal.conversation_id !== conversationId
            || signal.from_user_id === currentUserId) return;

        if (signal.kind === 'hangup') {
            stopCall();
            callStatus.textContent = 'The other user ended the call.';
            return;
        }
        if (signal.kind === 'offer') {
            if (peerConnection || pendingOffer) {
                callStatus.textContent = 'Another call is already in progress.';
                return;
            }
            pendingOffer = signal.payload;
            updateControls(false, true);
            callStatus.textContent = `Incoming ${signal.payload.media} call. Accept to enable your camera or microphone.`;
            return;
        }
        if (signal.kind === 'answer') {
            if (!peerConnection || peerConnection.signalingState !== 'have-local-offer') return;
            await peerConnection.setRemoteDescription({
                type: signal.payload.type,
                sdp: signal.payload.sdp,
            });
            await addPendingCandidates();
            callStatus.textContent = 'Connecting call…';
            return;
        }
        if (signal.kind === 'ice') {
            if (!peerConnection || !peerConnection.remoteDescription) {
                pendingCandidates.push(signal.payload);
            } else {
                await peerConnection.addIceCandidate(signal.payload);
            }
        }
    }

    if (!socket) {
        callStatus.textContent = 'Real-time chat is unavailable in this browser.';
    } else {
        socket.on('webrtc_signal', (signal) => {
            handleSignal(signal).catch((error) => {
                callStatus.textContent = error.message || 'Could not process the call signal.';
            });
        });
        socket.on('webrtc_error', ({ message }) => {
            callStatus.textContent = message || 'The call signal was rejected.';
        });
        startAudioCall.addEventListener('click', () => startCall('audio'));
        startVideoCall.addEventListener('click', () => startCall('video'));
        acceptCall.addEventListener('click', answerCall);
        declineCall.addEventListener('click', () => {
            stopCall(true);
            callStatus.textContent = 'Call declined.';
        });
        hangupCall.addEventListener('click', () => {
            stopCall(true);
            callStatus.textContent = 'Call ended.';
        });
        window.addEventListener('pagehide', () => stopCall(true), { once: true });
    }
}
