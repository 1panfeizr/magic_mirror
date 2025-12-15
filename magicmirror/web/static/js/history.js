// History 页面主要 JavaScript 逻辑

// 初始化图表实例
let historyChart = echarts.init(document.getElementById('history-chart'));
let emotionChart = echarts.init(document.getElementById('emotion-pie'));

// ==========================================
// 1. 拉取后端真实历史数据
// ==========================================
async function fetchHistoryData(days) {
    try {
        const res = await fetch(`/api/history/health?days=${days}`);
        const data = await res.json();
        if (data.error) {
            console.error('获取历史数据失败:', data.error);
        }
        return {
            dates: data.dates || [],
            temps: data.temps || [],
            skins: data.skins || []
        };
    } catch (err) {
        console.error('请求历史数据异常:', err);
        return { dates: [], temps: [], skins: [] };
    }
}

// ==========================================
// 2. 渲染混合图表 (折线 + 柱状)
// ==========================================
async function renderHistoryChart(days) {
    const data = await fetchHistoryData(days);

    const option = {
        tooltip: {
            trigger: 'axis',
            axisPointer: { type: 'shadow' },
            backgroundColor: 'rgba(255, 255, 255, 0.95)',
            textStyle: { color: '#333' }
        },
        legend: {
            data: ['体温', '皮肤评分'],
            bottom: 0
        },
        grid: {
            left: '3%', right: '4%', bottom: '10%', top: '10%',
            containLabel: true
        },
        xAxis: {
            data: data.dates,
            axisLine: { lineStyle: { color: '#ccc' } },
            axisLabel: { color: '#666' }
        },
        yAxis: [
            {
                type: 'value',
                name: '体温 (°C)',
                min: 35, max: 40,
                position: 'left',
                axisLine: { show: true, lineStyle: { color: '#FF6B6B' } },
                splitLine: { show: false }
            },
            {
                type: 'value',
                name: '评分',
                min: 0, max: 100,
                position: 'right',
                axisLine: { show: true, lineStyle: { color: '#4ECDC4' } },
                splitLine: { lineStyle: { type: 'dashed', color: '#eee' } }
            }
        ],
        // --- 核心动画配置 ---
        animationEasing: 'elasticOut',
        series: [
            {
                name: '体温',
                type: 'line',
                smooth: true,
                data: data.temps,
                itemStyle: { color: '#FF6B6B' },
                lineStyle: { width: 3 },
                // 标记异常发烧点
                markPoint: {
                    data: data.temps.map((val, idx) => {
                        if (val == null) return null;
                        return val > 37.3 ? {
                            coord: [idx, val],
                            value: '发热',
                            itemStyle: { color: '#FF4444' }
                        } : null;
                    }).filter(item => item)
                },
                // 动画延迟：从左到右弹出
                animationDelay: (idx) => idx * 50
            },
            {
                name: '皮肤评分',
                type: 'bar',
                yAxisIndex: 1,
                data: data.skins,
                barWidth: '40%', // 柱子宽度
                itemStyle: {
                    color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                        { offset: 0, color: '#4ECDC4' },
                        { offset: 1, color: '#556270' }
                    ]),
                    borderRadius: [5, 5, 0, 0]
                },
                // 动画延迟：比折线稍晚一点出来
                animationDelay: (idx) => idx * 50 + 200
            }
        ]
    };

    historyChart.clear(); // 清除旧图表以重置动画
    historyChart.setOption(option);

    // 加载真实的情绪数据
    loadEmotionData();
}

// ==========================================
// 3. 从后端加载真实情绪数据
// ==========================================
async function loadEmotionData() {
    try {
        const response = await fetch('/api/photos/statistics');
        const stats = await response.json();

        if (stats.error) {
            console.error('加载情绪统计失败:', stats.error);
            // 使用默认数据
            renderEmotionPie({ '暂无数据': 1 });
            return;
        }

        // 获取情绪统计数据
        const emotionCounts = stats.emotion_distribution || {};

        // 如果没有数据，显示提示
        if (Object.keys(emotionCounts).length === 0) {
            renderEmotionPie({ '暂无照片': 1 });
        } else {
            renderEmotionPie(emotionCounts);
        }

    } catch (error) {
        console.error('获取情绪数据失败:', error);
        renderEmotionPie({ '加载失败': 1 });
    }
}

// ==========================================
// 4. 渲染情绪饼图
// ==========================================
function renderEmotionPie(emotionCounts) {
    const pieData = Object.entries(emotionCounts).map(([name, value]) => ({ name, value }));

    const option = {
        color: ['#f6d365', '#84fab0', '#a18cd1', '#ff9a9e'],
        tooltip: { trigger: 'item' },
        series: [
            {
                name: '情绪分布',
                type: 'pie',
                radius: ['40%', '70%'],
                avoidLabelOverlap: false,
                itemStyle: {
                    borderRadius: 10,
                    borderColor: '#fff',
                    borderWidth: 2
                },
                label: { show: false, position: 'center' },
                emphasis: {
                    label: {
                        show: true,
                        fontSize: 18,
                        fontWeight: 'bold'
                    }
                },
                labelLine: { show: false },
                data: pieData
            }
        ]
    };

    emotionChart.clear();
    emotionChart.setOption(option);
}

// ==========================================
// 5. 交互逻辑
// ==========================================
window.switchRange = function (days, btn) {
    // UI 切换
    document.querySelectorAll('.btn-group .btn').forEach(b => {
        b.classList.remove('active', 'btn-secondary');
        b.classList.add('btn-outline-secondary');
    });
    btn.classList.remove('btn-outline-secondary');
    btn.classList.add('active', 'btn-secondary');

    // 更新标题文本
    const titleEl = document.getElementById('time-range-text');
    if (titleEl) {
        titleEl.innerText = `过去 ${days} 天的身体数据趋势`;
    }

    // 数据更新
    renderHistoryChart(days);
}

/* ==========================================
   6. 实时异常监测系统 (规则引擎)
   ========================================== */

// --- A. 定义告警规则配置 ---
// 这里是你的"算法"，可以随意调整阈值、图标和文案
const anomalyRules = [
    // ============ 1. 身体健康类 ============
    {
        key: 'body_temp',
        source: 'sensor',
        check: (val) => val > 38.0, // 高热
        level: 'danger',
        icon: 'bi-thermometer-high',
        getTitle: (val) => `体温异常 (${val.toFixed(1)}°C)`,
        desc: '检测到发热症状，建议立即就医'
    },
    {
        key: 'body_temp',
        source: 'sensor',
        check: (val) => val > 37.3 && val <= 38.0, // 低热
        level: 'warning',
        icon: 'bi-thermometer-high',
        getTitle: (val) => `体温偏高 (${val.toFixed(1)}°C)`,
        desc: '检测到轻微发热，请注意休息并多喝水'
    },
    {
        key: 'body_temp',
        source: 'sensor',
        check: (val) => val < 35.0 && val > 0,
        level: 'warning',
        icon: 'bi-thermometer-snow',
        getTitle: (val) => `体温偏低 (${val.toFixed(1)}°C)`,
        desc: '体温低于正常范围，注意保暖'
    },

    // ============ 2. 居家环境类 ============
    {
        key: 'temperature',
        source: 'sensor',
        check: (val) => val < 10,
        level: 'danger',
        icon: 'bi-snow3',
        getTitle: (val) => `室内极冷 (${val.toFixed(1)}°C)`,
        desc: '室温过低，可能影响健康，请立即采暖'
    },
    {
        key: 'temperature',
        source: 'sensor',
        check: (val) => val >= 10 && val < 16,
        level: 'info',
        icon: 'bi-snow2',
        getTitle: (val) => `室内较冷 (${val.toFixed(1)}°C)`,
        desc: '室温较低，建议开启暖气'
    },
    {
        key: 'temperature',
        source: 'sensor',
        check: (val) => val > 32,
        level: 'danger',
        icon: 'bi-fire',
        getTitle: (val) => `室内酷热 (${val.toFixed(1)}°C)`,
        desc: '室温过高，可能中暑，请立即降温'
    },
    {
        key: 'temperature',
        source: 'sensor',
        check: (val) => val > 28 && val <= 32,
        level: 'warning',
        icon: 'bi-brightness-high',
        getTitle: (val) => `室内闷热 (${val.toFixed(1)}°C)`,
        desc: '室温较高，注意通风降温'
    },

    // 湿度检测（更细化）
    {
        key: 'humidity',
        source: 'sensor',
        check: (val) => val < 20,
        level: 'danger',
        icon: 'bi-droplet-half',
        getTitle: (val) => `空气极度干燥 (${val.toFixed(0)}%)`,
        desc: '湿度过低，可能导致呼吸道不适，建议加湿'
    },
    {
        key: 'humidity',
        source: 'sensor',
        check: (val) => val >= 20 && val < 40,
        level: 'warning',
        icon: 'bi-droplet',
        getTitle: (val) => `空气干燥 (${val.toFixed(0)}%)`,
        desc: '湿度偏低，建议开启加湿器'
    },
    {
        key: 'humidity',
        source: 'sensor',
        check: (val) => val > 85,
        level: 'warning',
        icon: 'bi-cloud-drizzle-fill',
        getTitle: (val) => `空气潮湿 (${val.toFixed(0)}%)`,
        desc: '湿度过高，注意防潮防霉'
    },
    {
        key: 'humidity',
        source: 'sensor',
        check: (val) => val > 70 && val <= 85,
        level: 'info',
        icon: 'bi-cloud-drizzle',
        getTitle: (val) => `湿度较高 (${val.toFixed(0)}%)`,
        desc: '空气湿度偏高，注意通风'
    },

    // 光照检测（分时段）
    {
        key: 'light_level',
        source: 'sensor',
        check: (val) => val < 50,
        condition: () => { const h = new Date().getHours(); return h >= 8 && h < 18; }, // 白天
        level: 'secondary',
        icon: 'bi-lightbulb-off',
        getTitle: (val) => `光线不足 (${val.toFixed(0)} Lux)`,
        desc: '白天采光差，建议开灯保护视力'
    },
    {
        key: 'light_level',
        source: 'sensor',
        check: (val) => val > 800,
        condition: () => { const h = new Date().getHours(); return h >= 22 || h < 6; }, // 夜间
        level: 'info',
        icon: 'bi-lightbulb',
        getTitle: (val) => `夜间灯光过亮 (${val.toFixed(0)} Lux)`,
        desc: '夜间光线过强，影响睡眠质量'
    },

    // ============ 3. 户外天气类 (百度API) ============
    {
        key: 'wind_class',
        source: 'weather',
        check: (val) => {
            const match = val.match(/\d+/g);
            if (match) {
                const maxWind = Math.max(...match.map(Number));
                return maxWind >= 7; // 强风警报
            }
            return false;
        },
        level: 'danger',
        icon: 'bi-tornado',
        getTitle: (val) => `户外大风 (${val})`,
        desc: '风力强劲，不建议外出，注意安全'
    },
    {
        key: 'wind_class',
        source: 'weather',
        check: (val) => {
            const match = val.match(/\d+/g);
            if (match) {
                const maxWind = Math.max(...match.map(Number));
                return maxWind >= 4 && maxWind < 7;
            }
            return false;
        },
        level: 'warning',
        icon: 'bi-wind',
        getTitle: (val) => `户外有风 (${val})`,
        desc: '外面风较大，出门注意防护'
    },

    // 体感温度（更细化）
    {
        key: 'feels_like',
        source: 'weather',
        check: (val) => {
            const temp = parseInt(val);
            return !isNaN(temp) && temp < -5;
        },
        level: 'danger',
        icon: 'bi-thermometer-snow',
        getTitle: (val) => `户外严寒 (${val}°C)`,
        desc: '体感温度极低，外出请做好保暖措施'
    },
    {
        key: 'feels_like',
        source: 'weather',
        check: (val) => {
            const temp = parseInt(val);
            return !isNaN(temp) && temp >= -5 && temp < 5;
        },
        level: 'info',
        icon: 'bi-cloud-snow',
        getTitle: (val) => `户外寒冷 (${val}°C)`,
        desc: '体感温度较低，出门记得添衣'
    },
    {
        key: 'feels_like',
        source: 'weather',
        check: (val) => {
            const temp = parseInt(val);
            return !isNaN(temp) && temp > 35;
        },
        level: 'danger',
        icon: 'bi-sun-fill',
        getTitle: (val) => `户外酷暑 (${val}°C)`,
        desc: '体感温度过高，避免中暑，减少外出'
    },

    // 天气现象检测
    {
        key: 'text',
        source: 'weather',
        check: (val) => val.includes('暴雨') || val.includes('大雨'),
        level: 'danger',
        icon: 'bi-cloud-rain-heavy-fill',
        getTitle: (val) => `户外${val}`,
        desc: '强降雨天气，请勿外出，注意安全'
    },
    {
        key: 'text',
        source: 'weather',
        check: (val) => (val.includes('雨') || val.includes('雪')) && !val.includes('暴') && !val.includes('大'),
        level: 'info',
        icon: 'bi-umbrella',
        getTitle: (val) => `户外${val}`,
        desc: '出门记得带伞'
    },
    {
        key: 'text',
        source: 'weather',
        check: (val) => val.includes('雾') || val.includes('霾'),
        level: 'warning',
        icon: 'bi-cloud-haze2-fill',
        getTitle: (val) => `户外${val}`,
        desc: '能见度低，出行注意安全，建议戴口罩'
    },
    {
        key: 'text',
        source: 'weather',
        check: (val) => val.includes('雷'),
        level: 'danger',
        icon: 'bi-cloud-lightning-rain-fill',
        getTitle: (val) => `户外${val}`,
        desc: '雷电天气，请待在室内，远离高处'
    }
];

// --- B. 核心检测与渲染逻辑 ---
async function checkAndRenderAnomalies() {
    const listEl = document.getElementById('abnormal-list');

    try {
        // 1. 并行请求传感器和天气数据
        const [sensorRes, weatherRes] = await Promise.all([
            fetch('/api/sensors/current'),
            fetch('/api/weather/current')
        ]);

        const sensorData = await sensorRes.json();
        const weatherData = await weatherRes.json();

        // 数据预处理 (确保 weatherData.now 存在)
        const weatherNow = (weatherData && weatherData.now) ? weatherData.now : {};

        let anomalies = [];

        // 2. 遍历规则进行匹配
        anomalyRules.forEach(rule => {
            // 确定数据源
            const dataObj = rule.source === 'sensor' ? sensorData : weatherNow;
            const val = dataObj[rule.key];

            // 检查值是否存在
            if (val === undefined || val === null || val === '--') return;

            // 检查额外条件 (如时间限制)
            if (rule.condition && !rule.condition()) return;

            // 执行核心判断逻辑
            if (rule.check(val)) {
                anomalies.push({
                    level: rule.level,
                    icon: rule.icon,
                    title: rule.getTitle(val),
                    desc: rule.desc,
                    time: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
                });
            }
        });

        // 3. 渲染结果
        if (anomalies.length === 0) {
            // 一切正常的状态
            listEl.innerHTML = `
                <div class="text-center py-5">
                    <i class="bi bi-shield-check text-success" style="font-size: 2.5rem; opacity: 0.5;"></i>
                    <p class="text-muted mt-2 mb-0">各项指标一切正常</p>
                    <small class="text-black-50" style="font-size: 0.75rem">AI 持续监测中...</small>
                </div>
            `;
        } else {
            // 生成异常列表 HTML
            let html = '';
            anomalies.forEach(item => {
                // 根据 level 决定颜色
                let colorClass = 'text-primary';
                let bgClass = 'bg-primary';

                if (item.level === 'danger') { colorClass = 'text-danger'; bgClass = 'bg-danger'; }
                else if (item.level === 'warning') { colorClass = 'text-warning'; bgClass = 'bg-warning'; }
                else if (item.level === 'info') { colorClass = 'text-info'; bgClass = 'bg-info'; }
                else if (item.level === 'secondary') { colorClass = 'text-secondary'; bgClass = 'bg-secondary'; }

                html += `
                <div class="list-group-item border-0 d-flex align-items-center px-0 animate-slide-in">
                    <div class="icon-box ${bgClass} bg-opacity-10 ${colorClass} rounded-circle me-3">
                        <i class="bi ${item.icon}"></i>
                    </div>
                    <div class="flex-grow-1">
                        <div class="fw-bold text-dark">${item.title}</div>
                        <small class="text-muted">${item.desc}</small>
                    </div>
                    <small class="text-black-50 ms-2" style="font-size: 0.75rem">${item.time}</small>
                </div>
                `;
            });
            listEl.innerHTML = html;
        }

    } catch (e) {
        console.error("监测异常失败:", e);
        listEl.innerHTML = `<div class="text-center text-danger py-3">监测服务连接中断</div>`;
    }
}

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    renderHistoryChart(7);

    // 立即执行一次异常检测
    checkAndRenderAnomalies();

    // 每10秒刷新一次异常检测 (实时监测)
    setInterval(checkAndRenderAnomalies, 10000);
});

// 窗口自适应
window.onresize = () => {
    historyChart && historyChart.resize();
    emotionChart && emotionChart.resize();
};
