let generationChart;
let demandChart;
let priceChart;

function syncCharts(sourceChart) {
    const min = sourceChart.scales.x.min;
    const max = sourceChart.scales.x.max;

    [generationChart, demandChart, priceChart].forEach(chart => {
        if (chart && chart !== sourceChart) {
            chart.options.scales.x.min = min;
            chart.options.scales.x.max = max;
            chart.update("none");
        }
    });
}

function createZoomOptions() {
    return {
        pan: {
            enabled: true,
            mode: "x",
            onPanComplete({chart}) {
                syncCharts(chart);
            }
        },
        zoom: {
            wheel: { enabled: true },
            pinch: { enabled: true },
            mode: "x",
            onZoomComplete({chart}) {
                syncCharts(chart);
            }
        }
    };
}

function loadChart() {

    const dates = picker.selectedDates;
    if (dates.length !== 2) return;

    fetch("/market/chart-data", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            start: dates[0].toISOString(),
            end: dates[1].toISOString()
        })
    })
    .then(res => res.json())
    .then(data => {
        document.getElementById("chartsSection").style.display = "block";

        if (generationChart) generationChart.destroy();
        if (demandChart) demandChart.destroy();
        if (priceChart) priceChart.destroy();

        // ======================================
        // 1️⃣ STACKED GENERATION MIX
        // ======================================
        const genCtx = document.getElementById("generationChart").getContext("2d");

        generationChart = new Chart(genCtx, {
            type: "line",
            data: {
                labels: data.timestamps,
                datasets: [
                    { label: "Solar", data: data.solar, fill: true },
                    { label: "Hydro", data: data.hydro, fill: true },
                    { label: "Wind", data: data.wind, fill: true },
                    { label: "Nuclear", data: data.nuclear, fill: true },
                    { label: "Lignite", data: data.lignite, fill: true }
                ]
            },
            options: {
                responsive: true,
                interaction: { mode: "index", intersect: false },
                plugins: {
                    zoom: createZoomOptions()
                },
                scales: {
                    x: { stacked: true },
                    y: {
                        stacked: true,
                        title: {
                            display: true,
                            text: "Generation (MWh)"
                        }
                    }
                }
            }
        });

        // ======================================
        // 2️⃣ DEMAND
        // ======================================
        const demandCtx = document.getElementById("demandChart").getContext("2d");

        demandChart = new Chart(demandCtx, {
            type: "line",
            data: {
                labels: data.timestamps,
                datasets: [{
                    label: "Demand (MWh)",
                    data: data.demand
                }]
            },
            options: {
                responsive: true,
                interaction: { mode: "index", intersect: false },
                plugins: {
                    zoom: createZoomOptions()
                },
                scales: {
                    y: {
                        title: {
                            display: true,
                            text: "Demand (MWh)"
                        }
                    }
                }
            }
        });

        // ======================================
        // 3️⃣ PRICE
        // ======================================
        const priceCtx = document.getElementById("priceChart").getContext("2d");

        priceChart = new Chart(priceCtx, {
            type: "line",
            data: {
                labels: data.timestamps,
                datasets: [{
                    label: "Price (€/MWh)",
                    data: data.price
                }]
            },
            options: {
                responsive: true,
                interaction: { mode: "index", intersect: false },
                plugins: {
                    zoom: createZoomOptions()
                },
                scales: {
                    y: {
                        title: {
                            display: true,
                            text: "Price (€/MWh)"
                        }
                    }
                }
            }
        });

    })
    .catch(err => {
        console.error("Error loading chart data:", err);
    });
}