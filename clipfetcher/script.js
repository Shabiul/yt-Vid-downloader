document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('download-form');
    const input = document.getElementById('video-url');
    const startBtn = document.getElementById('start-btn');
    const loadingSpinner = document.getElementById('loading-spinner');

    // Results Sections
    const resultsSection = document.getElementById('results-section');
    const playlistSection = document.getElementById('playlist-section');

    // Video Elements
    const formatList = document.getElementById('format-list');
    const videoThumb = document.getElementById('video-thumb');
    const videoTitle = document.getElementById('video-title');
    const videoDuration = document.getElementById('video-duration');

    // Playlist Elements
    const playlistTitle = document.getElementById('playlist-title');
    const playlistList = document.getElementById('playlist-list');

    // Tabs
    const tabBtns = document.querySelectorAll('.tab-btn');
    let currentData = null;
    let activeTab = 'video';

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const url = input.value.trim();

        if (!url) {
            showError(input);
            return;
        }

        fetchInfo(url);
    });

    async function fetchInfo(url) {
        // Reset UI
        resultsSection.classList.add('hidden');
        playlistSection.classList.add('hidden');
        loadingSpinner.classList.remove('hidden');
        startBtn.disabled = true;
        startBtn.textContent = 'Processing...';

        try {
            const response = await fetch('/api/info', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ url })
            });

            const data = await response.json();
            console.log('Data received:', data);

            if (response.ok) {
                if (data.type === 'playlist') {
                    console.log('Rendering playlist');
                    renderPlaylist(data);
                } else {
                    console.log('Rendering video');
                    currentData = data;
                    renderVideoResults(data);
                }
            } else {
                alert('Error: ' + (data.error || 'Failed to fetch video info'));
            }
        } catch (error) {
            console.error('Error:', error);
            alert('Failed to connect to server. Make sure the backend is running.');
        } finally {
            loadingSpinner.classList.add('hidden');
            startBtn.disabled = false;
            startBtn.textContent = 'Start';
        }
    }

    function renderVideoResults(data) {
        // Update Video Info
        videoThumb.src = data.thumbnail;
        videoTitle.textContent = data.title;
        videoDuration.textContent = `Duration: ${formatDuration(data.duration)}`;

        // Render Formats
        renderFormatList();

        // Show Section
        resultsSection.classList.remove('hidden');
    }

    function renderPlaylist(data) {
        playlistTitle.textContent = data.title || 'Playlist';
        playlistList.innerHTML = '';

        data.entries.forEach(entry => {
            const item = document.createElement('div');
            item.className = 'playlist-item';
            item.innerHTML = `
                <div class="playlist-item-title">${entry.title}</div>
                <button class="select-btn">Select</button>
            `;

            // Add click handler to fetch this video
            item.addEventListener('click', () => {
                input.value = entry.url; // Update input for context
                fetchInfo(entry.url);
            });

            playlistList.appendChild(item);
        });

        playlistSection.classList.remove('hidden');
    }

    function renderFormatList() {
        formatList.innerHTML = '';

        if (!currentData || !currentData.formats) return;

        const formats = currentData.formats.filter(f => {
            if (activeTab === 'video') {
                return f.vcodec !== 'none'; // Show all videos (muxed and video-only)
            } else {
                return f.vcodec === 'none'; // Audio only
            }
        });

        // Fallback if no muxed video found, show all videos
        const displayFormats = formats.length > 0 ? formats : currentData.formats.filter(f => {
            if (activeTab === 'video') return f.ext === 'mp4';
            return f.ext === 'm4a' || f.ext === 'mp3' || f.ext === 'aac';
        });

        displayFormats.forEach(format => {
            const row = document.createElement('div');
            row.className = 'format-row';

            const fileSize = format.filesize ? formatBytes(format.filesize) : 'Unknown size';
            
            // Quality Column Content
            let qualityHtml = '';
            
            if (activeTab === 'video') {
                const res = format.resolution || 'Unknown';
                let badgeText = '';
                
                // Determine resolution badge
                if (res.includes('2160')) badgeText = '4K';
                else if (res.includes('1440')) badgeText = '2K';
                else if (res.includes('1080')) badgeText = 'FHD';
                else if (res.includes('720')) badgeText = 'HD';
                
                qualityHtml = `<span class="quality-text">${res}</span>`;
                
                if (badgeText) {
                    qualityHtml += `<span class="badge badge-res">${badgeText}</span>`;
                }
                
                // Silent badge for video-only streams - REMOVED as we now auto-merge
                // if (format.acodec === 'none') {
                //    qualityHtml += `<span class="badge badge-res" style="background:#eee; color:#999;">Silent</span>`;
                // }
                
                // Extension badge (optional, but good for clarity)
                // qualityHtml += `<span class="badge badge-ext">${format.ext.toUpperCase()}</span>`;
            } else {
                // Audio Tab
                qualityHtml = `<span class="quality-text">Audio</span>`;
                qualityHtml += `<span class="badge badge-ext">${format.ext.toUpperCase()}</span>`;
            }

            row.innerHTML = `
                <div class="col-quality">
                    ${qualityHtml}
                </div>
                <div class="col-size">
                    ${fileSize}
                </div>
                <div class="col-download">
                    <button class="download-btn">Download</button>
                </div>
            `;
            
            // Add click handler to the button
            const btn = row.querySelector('.download-btn');
            const shouldMerge = (activeTab === 'video' && format.acodec === 'none');
            btn.onclick = () => downloadVideo(currentData.url, format.format_id, currentData.title, format.ext, shouldMerge);

            formatList.appendChild(row);
        });

        if (displayFormats.length === 0) {
            formatList.innerHTML = '<p style="text-align:center; padding: 20px;">No formats found for this category.</p>';
        }
    }

    // Tab Switching
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            tabBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            activeTab = btn.dataset.tab;
            renderFormatList();
        });
    });

    function showError(input) {
        input.focus();
        input.style.borderColor = 'red';
        setTimeout(() => {
            input.style.borderColor = '#e0e0e0';
        }, 2000);
    }

    function formatDuration(seconds) {
        if (!seconds) return 'Unknown';
        const m = Math.floor(seconds / 60);
        const s = seconds % 60;
        return `${m}:${s.toString().padStart(2, '0')}`;
    }

    function formatBytes(bytes, decimals = 2) {
        if (!bytes) return '0 Bytes';
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    }
});

// Global download function
window.downloadVideo = (url, formatId, title, ext, shouldMerge) => {
    // Prefer passed URL, fallback to input
    const videoUrl = url || document.getElementById('video-url').value;
    
    let downloadUrl = `/api/download?url=${encodeURIComponent(videoUrl)}&format_id=${formatId}`;
    if (title) {
        downloadUrl += `&title=${encodeURIComponent(title)}`;
    }
    if (ext) {
        downloadUrl += `&ext=${encodeURIComponent(ext)}`;
    }
    if (shouldMerge) {
        downloadUrl += `&merge=true`;
    }
    window.location.href = downloadUrl;
};
