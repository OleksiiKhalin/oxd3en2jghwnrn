const scenarios = window.scenarios;
const labels = window.labels;
const tradingDetails = window.tradingDetails;

let defaultScenario = "Scenarij_77";

// If it exists, use it. Otherwise fallback to first scenario.
if (!scenarios.hasOwnProperty(defaultScenario)) {
    defaultScenario = Object.keys(scenarios)[0];
}

document.getElementById("scenarioSelect").value = defaultScenario;

let currentPrices = scenarios[defaultScenario];

let buyPoints = [];
let sellPoints = [];

let simulationInterval = null;
let simulationIndex = 0;
let simulationDetails = [];
let isRunning = false;

const ctx = document.getElementById('scenarioChart').getContext('2d');

const chart = new Chart(ctx, {
    type: 'line',
    data: {
        labels: labels,
        datasets: [
            {
                label: 'Price (€/MWh)',
                data: currentPrices,
                borderColor: '#2b7cd3',
                backgroundColor: 'rgba(43,124,211,0.2)',
                borderWidth: 2,
                pointRadius: 2,
                tension: 0.2
            },
            {
                label: 'Buy',
                data: [],
                borderColor: '#888888',
                backgroundColor: '#888888',
                pointBackgroundColor: '#888888',
                pointBorderColor: '#555555',
                pointRadius: 7,
                pointStyle: 'circle',
                showLine: false
            },
            {
                label: 'Sell',
                data: [],
                borderColor: '#1e8e3e',
                backgroundColor: '#1e8e3e',
                pointBackgroundColor: '#1e8e3e',
                pointBorderColor: '#0f5d26',
                pointRadius: 7,
                pointStyle: 'circle',
                showLine: false
            }
        ]
    },
    options: {
        animation: false,
        responsive: true,
        plugins: {
            legend: {
                labels: {
                    usePointStyle: true,
                    font: {
                        size: 14
                    }
                }
            },
            tooltip: {
                callbacks: {
                    label: function(context) {

                        const datasetLabel = context.dataset.label;
                        const point = context.raw;

                        if (datasetLabel === "Buy") {
                            return [
                                "BUY @ " + point.buy_price + " €/MWh",
                                "Cumulative Profit: " + point.cumulative_profit + " €"
                            ];
                        }

                        if (datasetLabel === "Sell") {
                            return [
                                "SELL @ " + point.sell_price + " €/MWh",
                                "Entry Price: " + point.buy_price + " €",
                                "Trade Profit: +" + point.trade_profit + " €",
                                "Cumulative Profit: " + point.cumulative_profit + " €"
                            ];
                        }

                        // Default (price line)
                        return "Price: " + context.parsed.y + " €";
                    }
                }
            },
            zoom: {
                pan: {
                    enabled: true,
                    mode: 'x',
                    threshold: 5
                },
                zoom: {
                    wheel: {
                        enabled: true
                    },
                    // drag: {
                    //     enabled: true,
                    //     borderColor: '#2b7cd3',
                    //     borderWidth: 1,
                    //     backgroundColor: 'rgba(43,124,211,0.15)'
                    // },
                    pinch: {
                        enabled: true
                    },
                    mode: 'x'
                }
            }
        },
        scales: {
            x: {
                ticks: {
                    maxRotation: 45,
                    minRotation: 45
                }
            }
        }
    }
});

chart.data.datasets[0].data = currentPrices;
chart.update();

document.getElementById("scenarioSelect").addEventListener("change", function() {

    stopSimulation();

    simulationIndex = 0;

    const selectedScenario = this.value;
    currentPrices = scenarios[selectedScenario];

    chart.data.datasets[0].data = currentPrices;
    chart.data.datasets[1].data = [];
    chart.data.datasets[2].data = [];

    chart.update();

    document.getElementById("liveProfit").innerText = 0;

    document.getElementById("simulationBtn").innerText = "Start Simulation";
    document.getElementById("resetBtn").style.display = "none";
});

function toggleSimulation() {

    const btn = document.getElementById("simulationBtn");
    const resetBtn = document.getElementById("resetBtn");

    // If running → pause
    if (simulationInterval !== null) {
        stopSimulation();
        btn.innerText = "Continue Simulation";
        return;
    }

    // If never started
    if (simulationIndex === 0) {
        startSimulation();
        btn.innerText = "Pause Simulation";
        resetBtn.style.display = "inline-block";
        return;
    }

    // If paused
    resumeSimulation();
    btn.innerText = "Pause Simulation";
}

function startSimulation() {

    const selectedScenario = document.getElementById("scenarioSelect").value;
    simulationDetails = tradingDetails[selectedScenario];

    buyPoints = [];
    sellPoints = [];

    chart.data.datasets[1].data = [];
    chart.data.datasets[2].data = [];

    document.getElementById("liveProfit").innerText = 0;

    simulationIndex = 0;

    simulationInterval = setInterval(runStep, 100);
}

function resumeSimulation() {
    simulationInterval = setInterval(runStep, 100);
}

function runStep() {

    if (simulationIndex >= simulationDetails.length) {

        stopSimulation();

        simulationIndex = 0;

        document.getElementById("simulationBtn").innerText = "Start Simulation";
        document.getElementById("resetBtn").style.display = "none";

        return;
    }

    const day = simulationDetails[simulationIndex];

    day.actions.forEach(action => {

        if (action.type === "buy") {
            buyPoints.push({
                x: day.date,
                y: day.price,
                ...action
            });
            chart.data.datasets[1].data = buyPoints;
        }

        if (action.type === "sell") {
            sellPoints.push({
                x: day.date,
                y: day.price,
                ...action
            });
            chart.data.datasets[2].data = sellPoints;

            document.getElementById("liveProfit").innerText =
                action.cumulative_profit.toFixed(2);
        }
    });

    chart.update();
    simulationIndex++;
}

function stopSimulation() {
    if (simulationInterval !== null) {
        clearInterval(simulationInterval);
        simulationInterval = null;
    }
}

function resetSimulation() {

    stopSimulation();

    simulationIndex = 0;

    buyPoints = [];
    sellPoints = [];

    chart.data.datasets[1].data = [];
    chart.data.datasets[2].data = [];

    chart.update();

    document.getElementById("liveProfit").innerText = 0;

    document.getElementById("simulationBtn").innerText = "Start Simulation";
    document.getElementById("resetBtn").style.display = "none";
}