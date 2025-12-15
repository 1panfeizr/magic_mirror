/* ========================================= */
/* PART 1: 语音助手交互核心逻辑 (后端录音模式) */
/* ========================================= */

// 全局状态变量
let isChatOpen = false;
let isMicActive = false;
let recordingStartTime = null;
let recordingInterval = null;
const RECORDING_DURATION = 5; // 录音时长（秒）

// 打开悬浮对话框
function openVoiceChat() {
    isChatOpen = true;
    document.getElementById('voice-chat-overlay').style.display = 'flex';

    // 设置初始消息的时间
    const initTimeEl = document.getElementById('init-msg-time');
    if (initTimeEl && !initTimeEl.innerText) {
        initTimeEl.innerText = getTimeString();
    }

    scrollToBottom();
}

// 强制关闭对话框 (点击 X 号)
function closeVoiceChat() {
    isChatOpen = false;
    stopListening(false); // 停止录音，不发送
    document.getElementById('voice-chat-overlay').style.display = 'none';
}

// 切换麦克风开关 (点击底部大按钮)
function toggleMicState() {
    if (!isMicActive) {
        startListening();
    } else {
        stopListening(true); // true = 认为是说完了，发送给 AI
    }
}

// 开始录音（使用后端录音API）
async function startListening() {
    isMicActive = true;

    // UI 变身 (变红、波纹动画)
    const btn = document.getElementById('mic-toggle-btn');
    btn.classList.add('listening');
    btn.innerHTML = `<i class="bi bi-mic-fill"></i><div class="ripple-ring"></div><div class="ripple-ring delay-1"></div>`;

    updateStatus('正在录音...');
    document.getElementById('mic-hint').innerText = `录音中 (${RECORDING_DURATION}秒)`;

    // 创建一个新的"正在输入"气泡
    createUserMessageBubble();
    updateUserMessage('正在录音...', false);

    // 开始倒计时显示
    recordingStartTime = Date.now();
    recordingInterval = setInterval(() => {
        const elapsed = Math.floor((Date.now() - recordingStartTime) / 1000);
        const remaining = RECORDING_DURATION - elapsed;
        if (remaining > 0) {
            document.getElementById('mic-hint').innerText = `录音中 (${remaining}秒)`;
            updateUserMessage(`正在录音... (${remaining}秒)`, false);
        }
    }, 100);

    try {
        // 调用后端录音API
        const response = await fetch('/api/voice/record_and_recognize', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ duration: RECORDING_DURATION })
        });

        const data = await response.json();

        // 停止倒计时
        if (recordingInterval) {
            clearInterval(recordingInterval);
            recordingInterval = null;
        }

        // 恢复UI
        isMicActive = false;
        btn.classList.remove('listening');
        btn.innerHTML = '<i class="bi bi-mic-fill"></i>';
        document.getElementById('mic-hint').innerText = '点击开始说话';

        if (data.success && data.text) {
            // 更新用户消息为识别结果
            updateUserMessage(data.text, true);
            getLastUserMessage(); // 移除pending状态

            // 发送给AI
            updateStatus('AI 思考中...');
            await sendToAi(data.text);
        } else {
            // 识别失败
            updateUserMessage('语音识别失败，请重试', true);
            getLastUserMessage();
            updateStatus(data.error || '识别失败');
        }
    } catch (error) {
        console.error('语音识别媒体设备:', error.message);

        // 停止倒计时
        if (recordingInterval) {
            clearInterval(recordingInterval);
            recordingInterval = null;
        }

        // 恢复UI
        isMicActive = false;
        btn.classList.remove('listening');
        btn.innerHTML = '<i class="bi bi-mic-fill"></i>';
        document.getElementById('mic-hint').innerText = '点击开始说话';

        updateUserMessage('录音失败: ' + error.message, true);
        getLastUserMessage();
        updateStatus('Error');
    }
}

// 停止录音（后端模式下自动完成，此函数用于取消）
function stopListening(shouldSendToAi = false) {
    // 取消录音倒计时
    if (recordingInterval) {
        clearInterval(recordingInterval);
        recordingInterval = null;
    }

    if (!isMicActive) {
        return; // 已经停止
    }

    isMicActive = false;

    // UI 恢复
    const btn = document.getElementById('mic-toggle-btn');
    btn.classList.remove('listening');
    btn.innerHTML = '<i class="bi bi-mic-fill"></i>';
    document.getElementById('mic-hint').innerText = '点击开始说话';

    // 如果用户手动点击停止，显示取消消息
    if (!shouldSendToAi) {
        const bubbles = document.querySelectorAll('.user-message.pending');
        if (bubbles.length > 0) {
            const last = bubbles[bubbles.length - 1];
            last.remove(); // 移除未完成的气泡
        }
        updateStatus('已取消');
    }
}

function updateStatus(text) {
    document.getElementById('chat-status').innerText = text;
}

// === 消息气泡管理 ===

// 创建用户空白气泡
function createUserMessageBubble() {
    const chatBody = document.getElementById('chat-body');
    const div = document.createElement('div');
    div.className = 'message user-message pending'; // pending 类标记这是当前正在输入的
    div.innerHTML = `<div class="message-content">...</div><div class="message-time">正在说话</div>`;
    chatBody.appendChild(div);
    scrollToBottom();
}

// 更新用户气泡内容 (流式上屏)
function updateUserMessage(text, isFinal) {
    const bubbles = document.querySelectorAll('.user-message.pending');
    if (bubbles.length === 0) return;
    const currentBubble = bubbles[bubbles.length - 1];
    currentBubble.querySelector('.message-content').innerText = text;
    scrollToBottom();
}

// 获取最后一条用户消息文本，并移除 pending 状态
function getLastUserMessage() {
    const bubbles = document.querySelectorAll('.user-message.pending');
    if (bubbles.length === 0) return '';
    const last = bubbles[bubbles.length - 1];
    last.classList.remove('pending');
    last.querySelector('.message-time').innerText = getTimeString();
    return last.querySelector('.message-content').innerText;
}

// === 发送给 AI 并流式显示回复 ===
async function sendToAi(text) {
    // 1. 创建 AI 气泡
    const chatBody = document.getElementById('chat-body');
    const aiDiv = document.createElement('div');
    aiDiv.className = 'message ai-message';
    const msgContentId = 'ai-msg-' + Date.now();
    aiDiv.innerHTML = `<div class="message-content typing-cursor" id="${msgContentId}"></div><div class="message-time">${getTimeString()}</div>`;
    chatBody.appendChild(aiDiv);
    scrollToBottom();

    try {
        // 2. 使用 SSE 流式接收 DeepSeek 响应
        const response = await fetch('/api/voice/chat_stream', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: text, history: [] })
        });

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        const msgEl = document.getElementById(msgContentId);
        let fullText = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');

            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const jsonStr = line.slice(6);
                    try {
                        const data = JSON.parse(jsonStr);
                        if (data.type === 'token' && data.content) {
                            fullText += data.content;
                            // 流式渲染Markdown（兼容新旧API）
                            let html;
                            if (typeof marked === 'function') {
                                html = marked(fullText);
                            } else if (marked.parse) {
                                html = marked.parse(fullText);
                            } else {
                                html = fullText.replace(/\n/g, '<br>');
                            }
                            msgEl.innerHTML = html;
                            msgEl.classList.add('markdown-content');
                            scrollToBottom();
                        } else if (data.type === 'done') {
                            msgEl.classList.remove('typing-cursor');
                            // 最终完整渲染一次Markdown
                            let html;
                            if (typeof marked === 'function') {
                                html = marked(fullText);
                            } else if (marked.parse) {
                                html = marked.parse(fullText);
                            } else {
                                html = fullText.replace(/\n/g, '<br>');
                            }
                            msgEl.innerHTML = html;
                            msgEl.classList.add('markdown-content');
                        } else if (data.type === 'error') {
                            msgEl.innerText = data.message || '对话出错';
                            msgEl.classList.remove('typing-cursor');
                        }
                    } catch (e) {
                        console.error('解析 SSE 数据失败:', e);
                    }
                }
            }
        }

        updateStatus('Ready');
    } catch (e) {
        console.error(e);
        document.getElementById(msgContentId).innerText = "网络连接错误，请检查服务器。";
        document.getElementById(msgContentId).classList.remove('typing-cursor');
        updateStatus('Error');
    }
}

// 打字机特效
function typeWriterEffect(elementId, text) {
    return new Promise(resolve => {
        const el = document.getElementById(elementId);
        let i = 0;
        const speed = 30; // 打字速度

        function type() {
            // 如果窗口被强制关闭，停止打字
            if (!isChatOpen) return;

            if (i < text.length) {
                el.innerText += text.charAt(i);
                i++;
                scrollToBottom();
                setTimeout(type, speed);
            } else {
                el.classList.remove('typing-cursor'); // 移除光标
                resolve();
            }
        }
        type();
    });
}

function scrollToBottom() {
    const chatBody = document.getElementById('chat-body');
    chatBody.scrollTop = chatBody.scrollHeight;
}

function getTimeString() {
    const now = new Date();
    return `${now.getHours()}:${String(now.getMinutes()).padStart(2, '0')}`;
}

const weatherIcons = {
    '晴': 'bi-sun-fill', '多云': 'bi-cloud-sun-fill', '阴': 'bi-cloud-fill',
    '小雨': 'bi-cloud-drizzle-fill', '中雨': 'bi-cloud-rain-fill', '大雨': 'bi-cloud-rain-heavy-fill',
    '雷阵雨': 'bi-cloud-lightning-rain-fill', '雪': 'bi-snow', '雾': 'bi-cloud-haze2-fill'
};

const cityMap = {
    '青岛市': 'Qingdao', '北京市': 'Beijing', '上海市': 'Shanghai',
    '杭州市': 'Hangzhou', '深圳市': 'Shenzhen', '广州市': 'Guangzhou'
};

/* ========================================= */
/* PART 2: 原有仪表盘业务逻辑 (图表/拍照等) */
/* ========================================= */

// 1. 时间与问候
function updateTimeAndGreeting() {
    const now = new Date();
    const hour = now.getHours();
    const dateOptions = { year: 'numeric', month: 'long', day: 'numeric', weekday: 'long' };
    const timeStr = now.toLocaleTimeString('zh-CN', { hour12: false });
    const dateStr = now.toLocaleDateString('zh-CN', dateOptions);

    const dateEl = document.getElementById('current-date-display');
    if (dateEl) dateEl.innerText = `${dateStr} ${timeStr}`;

    let greeting = "你好";
    let emoji = "👋";
    if (hour >= 6 && hour < 11) { greeting = "上午好"; emoji = "🌅"; }
    else if (hour >= 11 && hour < 14) { greeting = "中午好"; emoji = "☀️"; }
    else if (hour >= 14 && hour < 18) { greeting = "下午好"; emoji = "☕"; }
    else if (hour >= 18 && hour < 22) { greeting = "晚上好"; emoji = "🌙"; }
    else { greeting = "夜深了"; emoji = "✨"; }

    const textEl = document.getElementById('greeting-text');
    const emojiEl = document.getElementById('greeting-emoji');
    if (textEl) textEl.innerText = greeting;
    if (emojiEl) emojiEl.innerText = emoji;
}

// 2. 图表初始化
// 1. 图表相关变量
let lineChart = null;
// 存储图表数据队列 (最大存50个点，防止内存溢出)
const MAX_DATA_POINTS = 50;
let timeData = [];
let tempData = [];

function initCharts() {
    const lineEl = document.getElementById('temp-trend-chart');
    if (!lineEl) return;

    lineChart = echarts.init(lineEl);

    // 初始化一个空图表，等待数据填入
    lineChart.setOption({
        tooltip: {
            trigger: 'axis',
            backgroundColor: 'rgba(255, 255, 255, 0.95)',
            textStyle: { color: '#333' },
            formatter: function (params) {
                const item = params[0];
                return `<div style="font-weight:bold; margin-bottom:5px;">${item.name}</div>
                        <span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:${item.color};margin-right:5px;"></span>
                        室温: <b>${item.value}°C</b>`;
            }
        },
        grid: { top: 30, bottom: 30, left: 40, right: 20, containLabel: false },
        xAxis: {
            type: 'category',
            boundaryGap: false,
            data: timeData, // 初始为空
            axisLine: { lineStyle: { color: '#eee' } },
            axisLabel: { color: '#999', fontSize: 11 }
        },
        yAxis: {
            type: 'value',
            scale: true, // 自适应Y轴范围，不再固定18-28，根据数据变化
            splitLine: { lineStyle: { type: 'dashed', color: '#f5f5f5' } },
            axisLabel: { color: '#999', formatter: '{value}°C' }
        },
        series: [{
            name: '室温',
            type: 'line',
            smooth: true, // 平滑曲线
            showSymbol: false,
            symbol: 'circle',
            symbolSize: 8,
            sampling: 'lttb',
            itemStyle: { color: '#FF6B6B' },
            // 高级感：渐变面积
            areaStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                    { offset: 0, color: 'rgba(255, 107, 107, 0.5)' },
                    { offset: 1, color: 'rgba(255, 107, 107, 0.01)' }
                ])
            },
            data: tempData // 初始为空
        }]
    });
}

// 2. 数据刷新与图表更新 (每5秒调用)
async function refreshData() {
    try {
        const res = await fetch('/api/sensors/current');
        const data = await res.json();

        // --- 更新卡片数值 (无数据则显示 --) ---

        // 1. 身体温度
        const bodyTempEl = document.getElementById('body-temp');
        if (data.body_temp !== null && data.body_temp !== undefined) {
            bodyTempEl.innerText = data.body_temp.toFixed(1);
            // 更新进度条
            let p = (data.body_temp - 35) / 5 * 100;
            const bar = document.getElementById('body-temp-bar');
            if (bar) bar.style.width = Math.min(Math.max(p, 0), 100) + '%';
            // 更新状态文字
            document.getElementById('body-temp-status').innerText = data.body_temp > 37.3 ? "体温偏高" : "体温正常";
        } else {
            bodyTempEl.innerText = '--';
            document.getElementById('body-temp-status').innerText = '等待检测...';
        }

        // 2. 居家环境 (室温 & 湿度)
        document.getElementById('temperature').innerText = (data.temperature !== null) ? data.temperature.toFixed(1) : '--';
        document.getElementById('humidity').innerText = (data.humidity !== null) ? data.humidity.toFixed(1) : '--';

        // 3. 状态评分 & 光照
        document.getElementById('light-level').innerText = (data.light_level !== null) ? data.light_level.toFixed(0) : '--';
        document.getElementById('skin-score').innerText = data.skin_score || '--';

        // --- 更新图表 (仅当有温度数据时) ---
        if (lineChart && data.temperature !== null && data.temperature !== undefined) {
            const now = new Date();
            const timeStr = `${now.getHours()}:${String(now.getMinutes()).padStart(2, '0')}:${String(now.getSeconds()).padStart(2, '0')}`;

            // 推入新数据
            timeData.push(timeStr);
            tempData.push(data.temperature.toFixed(1));

            // 保持队列长度
            if (timeData.length > MAX_DATA_POINTS) {
                timeData.shift();
                tempData.shift();
            }

            // 刷新图表
            lineChart.setOption({
                xAxis: { data: timeData },
                series: [{ data: tempData }]
            });
        }

    } catch (e) {
        console.error("Refresh failed", e);
        // 出错时不显示假数据，保持现有状态或显示 --
    }
}

// 3. 数据刷新
const emotionConfig = {
    'happy': { emoji: '😄', text: '开心' },
    'sad': { emoji: '🥺', text: '难过' },
    'angry': { emoji: '😡', text: '生气' },
    'neutral': { emoji: '☕', text: '平静' },
    'surprised': { emoji: '✨', text: '惊讶' }
};

// 加载今日最新情绪
async function loadTodayEmotion() {
    try {
        const res = await fetch('/api/photos/recent?limit=20');
        const data = await res.json();

        if (!data.photos || data.photos.length === 0) {
            // 没有照片，保持显示 "--"
            return;
        }

        // 获取今天的日期（年月日）
        const today = new Date();
        today.setHours(0, 0, 0, 0);

        // 查找今天拍摄的最新照片
        const todayPhoto = data.photos.find(photo => {
            const photoDate = new Date(photo.timestamp);
            photoDate.setHours(0, 0, 0, 0);
            return photoDate.getTime() === today.getTime();
        });

        if (todayPhoto && todayPhoto.emotion && emotionConfig[todayPhoto.emotion]) {
            const eText = document.getElementById('emotion-text');
            const eEmoji = document.getElementById('emotion-emoji');
            if (eText) eText.innerText = emotionConfig[todayPhoto.emotion].text;
            if (eEmoji) eEmoji.innerText = emotionConfig[todayPhoto.emotion].emoji;
        }
        // 如果没有今天的照片，保持显示 "--"

    } catch (e) {
        console.error("Load today emotion failed", e);
    }
}

// 4. 拍照与通知
async function capturePhoto(event) {
    const btn = event.target.closest('button');
    const originalText = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<i class="bi bi-camera-fill"></i> 拍照中...';

    try {
        const response = await fetch('/api/photos/capture', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({}) });
        const data = await response.json();

        if (data.success) {
            btn.innerHTML = '<i class="bi bi-check-circle-fill"></i> 拍照成功！';
            btn.style.background = '#84fab0';
            const message = `📸 ${data.message}\n✨ 您看起来很${data.emotion_text || '棒'}！`;
            showNotification(message, '✨');
        } else {
            throw new Error(data.error);
        }
    } catch (error) {
        btn.innerHTML = '<i class="bi bi-x-circle-fill"></i> 失败';
        btn.style.background = '#ff6b6b';
        showNotification('拍照失败，请检查摄像头', '❌');
    }

    setTimeout(() => {
        btn.innerHTML = originalText;
        btn.style.background = '';
        btn.disabled = false;
    }, 2000);
}

function showNotification(message, emoji) {
    const notification = document.createElement('div');
    // 注意：样式已经在 CSS 中定义，这里只负责创建 DOM
    notification.style.cssText = `position: fixed; top: 20px; right: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px 25px; border-radius: 15px; box-shadow: 0 10px 30px rgba(0,0,0,0.3); z-index: 10000; animation: slideIn 0.5s ease-out; font-size: 1.1rem; max-width: 400px; display: flex; align-items: center; gap: 15px;`;
    notification.innerHTML = `<span style="font-size: 2.5rem;">${emoji}</span><div style="flex: 1; line-height: 1.5;">${message}</div>`;
    document.body.appendChild(notification);
    setTimeout(() => {
        notification.style.transition = 'opacity 0.5s';
        notification.style.opacity = '0';
        setTimeout(() => notification.remove(), 500);
    }, 3000);
}

// 5. AI 建议
async function generateSuggestion(event) {
    const suggestionEl = document.getElementById('ai-suggestion-text');
    const btn = event.target.closest('button');
    const originalText = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<i class="bi bi-hourglass-split"></i> AI 分析中...';
    suggestionEl.innerHTML = '<i class="bi bi-hourglass-split"></i> DeepSeek 正在分析...';

    try {
        const response = await fetch('/api/health/suggestion');
        const data = await response.json();
        if (data.suggestion) {
            // 使用marked.js渲染Markdown（兼容新旧API）
            let markdownHtml;
            if (typeof marked === 'function') {
                markdownHtml = marked(data.suggestion);  // 旧版API
            } else if (marked.parse) {
                markdownHtml = marked.parse(data.suggestion);  // 新版API
            } else {
                markdownHtml = data.suggestion;  // fallback，直接显示原文
            }
            suggestionEl.innerHTML = markdownHtml + '<br><small class="text-muted">（由 DeepSeek 生成）</small>';
            // 添加CSS类以美化Markdown输出
            suggestionEl.classList.add('markdown-content');
        } else {
            suggestionEl.innerHTML = '暂时无法生成建议。<br><small class="text-muted">（API 未配置）</small>';
        }
    } catch (error) {
        suggestionEl.innerHTML = '获取建议失败。';
    }
    btn.innerHTML = originalText;
    btn.disabled = false;
}

async function updateWeather() {
    try {
        const res = await fetch('/api/weather/current');
        const data = await res.json();

        // 检查后端是否返回了有效数据 (根据你提供的JSON结构)
        if (data && data.location && data.now) {
            const loc = data.location;
            const now = data.now;
            const today = data.forecasts ? data.forecasts[0] : {};

            // 1. 地点
            const cityNameRaw = loc.city;
            const cityNameEn = cityMap[cityNameRaw] || "City";
            document.getElementById('city-en').innerText = cityNameEn;

            const province = loc.province ? loc.province.replace('省', '') : '';
            const city = loc.city ? loc.city.replace('市', '') : '';
            document.getElementById('location-cn').innerText = `${province} · ${city}`;

            // 2. 日期 (格式: 2025-12-03 -> 12/03)
            if (today && today.date) {
                const dateParts = today.date.split('-');
                if (dateParts.length === 3) {
                    document.getElementById('date-text').innerText = `${dateParts[1]}/${dateParts[2]}`;
                }
                document.getElementById('week-text').innerText = today.week || '';
            }

            // 3. 主天气
            document.getElementById('current-temp').innerText = now.temp;
            document.getElementById('weather-text').innerText = now.text;

            // 4. 详细数据
            document.getElementById('val-feels').innerText = now.feels_like;
            document.getElementById('val-humidity').innerText = now.humidity;
            document.getElementById('val-wind-dir').innerText = now.wind_dir || '风向';
            document.getElementById('val-wind-class').innerText = now.wind_class || '--';

            // 5. 图标
            const iconEl = document.getElementById('weather-icon');
            iconEl.className = 'bi weather-icon-lg';
            let iconClass = 'bi-cloud-sun-fill';

            const txt = now.text;
            if (weatherIcons[txt]) iconClass = weatherIcons[txt];
            else if (txt.includes('雨')) iconClass = 'bi-cloud-rain-fill';
            else if (txt.includes('晴')) iconClass = 'bi-sun-fill';
            else if (txt.includes('雪')) iconClass = 'bi-snow';

            iconEl.classList.add(iconClass);
        }
    } catch (e) {
        console.error("更新天气失败:", e);
    }
}

// === 启动 ===
document.addEventListener('DOMContentLoaded', function () {
    updateTimeAndGreeting();
    setInterval(updateTimeAndGreeting, 1000);
    initCharts();
    // 立即刷新一次
    refreshData();
    // 修改为 5000ms (5秒) 刷新一次，配合曲线图更新
    setInterval(refreshData, 5000);
    loadTodayEmotion();
    // 天气
    if (typeof updateWeather === 'function') {
        updateWeather();
        setInterval(updateWeather, 600000);
    }
    window.onresize = () => {
        if (lineChart) lineChart.resize();
    };
});