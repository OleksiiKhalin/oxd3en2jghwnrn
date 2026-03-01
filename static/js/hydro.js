let linearChart = null;
let nonlinearChart = null;
const xData = HYDRO_DATA.x;
const yData = HYDRO_DATA.y;
const k = HYDRO_DATA.linear_k;
const n = HYDRO_DATA.linear_n;

function calculateNL() {

    const inflow = document.getElementById("inflow_nl").value;
    const resultElement = document.getElementById("result_nl");

    fetch("/hydro/predict_nl", {
        method: "POST",
        headers: {
            "Content-Type": "application/x-www-form-urlencoded"
        },
        body: `inflow=${inflow}`
    })
    .then(response => response.json())
    .then(data => {

        resultElement.style.display = "block";

        if (data.error) {
            resultElement.style.color = "red";
            resultElement.innerText = data.error;
            return;
        }

        resultElement.style.color = "black";
        resultElement.innerText =
            `Predicted production: ${data.prediction} MWh/day`;
    });
}

function drawLinearChart(predX, predY) {

    document.getElementById("chart").style.display = "block";

    const ctx = document.getElementById('chart').getContext('2d');

    const regressionLineX = [Math.min(...xData), Math.max(...xData)];
    const regressionLineY = regressionLineX.map(x => k * x + n);

    if (linearChart) {
        linearChart.destroy();
    }
    linearChart = new Chart(ctx, {
        type: 'scatter',
        data: {
            datasets: [
                {
                    label: 'Dataset Points',
                    data: xData.map((x, i) => ({x: x, y: yData[i]})),
                    backgroundColor: 'rgba(54, 162, 235, 0.6)',  // blue points
                    borderColor: 'rgba(54, 162, 235, 1)',
                    pointRadius: 4,
                    order: 3
                },
                {
                    label: 'Regression Line',
                    type: 'line',
                    data: regressionLineX.map((x, i) => ({x: x, y: regressionLineY[i]})),
                    borderColor: '#e74c3c',   // red line
                    borderWidth: 3,
                    fill: false,
                    order: 2
                },
                {
                    label: 'Predicted Value',
                    type: 'scatter',
                    data: [{x: Number(predX), y: predY}],
                    pointRadius: 12,
                    pointHoverRadius: 14,
                    pointBorderWidth: 3,
                    backgroundColor: 'orange',
                    borderColor: 'black',
                    order: 0
                }
            ]
        },
        options: {
            responsive: true,
            scales: {
                x: {
                    title: { display: true, text: "River Flow (m³/s)" }
                },
                y: {
                    title: { display: true, text: "Production (MWh/day)" }
                }
            }
        }
    });
}

function calculate() {
    const inflow = document.getElementById("inflow").value;
    const resultEl = document.getElementById("result");
    const chartEl = document.getElementById("chart");

    fetch("/hydro/predict", {
        method: "POST",
        headers: {
            "Content-Type": "application/x-www-form-urlencoded"
        },
        body: "inflow=" + inflow
    })
    .then(response => response.json())
    .then(data => {

        // ✅ STOP if backend returned error
        if (data.error) {
            resultEl.style.display = "block";
            resultEl.innerHTML = data.error;

            chartEl.style.display = "none";   // hide chart
            return;                           // 🚨 IMPORTANT: stop execution
        }

        // If valid prediction
        resultEl.style.display = "block";
        resultEl.innerHTML =
            "Predicted production: " + data.prediction + " MWh/day";

        chartEl.style.display = "block";

        // draw chart here
        drawLinearChart(inflow, data.prediction);
    });
}

function calculateNL() {

    const inflowInput = document.getElementById("inflow_nl");
    const resultElement = document.getElementById("result_nl");

    const inflow = parseFloat(inflowInput.value);
    const min = HYDRO_DATA.x_min;
    const max = HYDRO_DATA.x_max;

    resultElement.style.display = "block";

    if (isNaN(inflow)) {
        resultElement.style.color = "red";
        resultElement.innerText = "Please enter a valid number.";
        return;
    }

    if (inflow < min || inflow > max) {
        resultElement.style.color = "red";
        resultElement.innerText =
            `Inflow must be between ${min.toFixed(2)} and ${max.toFixed(2)} m³/s`;
        return;
    }

    fetch("/hydro/predict_nl", {
        method: "POST",
        headers: {
            "Content-Type": "application/x-www-form-urlencoded"
        },
        body: `inflow=${inflow}`
    })
    .then(response => response.json())
    .then(data => {

        if (data.error) {
            resultElement.style.color = "red";
            resultElement.innerText = data.error;
            return;
        }

        resultElement.style.color = "black";
        resultElement.innerText =
            `Predicted production: ${data.prediction} MWh/day`;

        drawBestPolynomialChart(inflow, data.prediction);
    });
}

function drawBestPolynomialChart(predX, predY) {

    const ctx = document.getElementById('chart_nl').getContext('2d');
    document.getElementById("chart_nl").style.display = "block";

    // ✅ Destroy previous chart if it exists
    if (nonlinearChart) {
        nonlinearChart.destroy();
    }

    const xData = HYDRO_DATA.x;
    const yData = HYDRO_DATA.y;

    const bestModel = HYDRO_DATA.poly_models.best_model;
    const coeffs = bestModel.coefficients;
    const degree = coeffs.length - 1;

    let curveX = [];
    let curveY = [];

    const minX = Math.min(...xData);
    const maxX = Math.max(...xData);

    for (let x = minX; x <= maxX; x += 5) {
        let y = 0;
        for (let i = 0; i < coeffs.length; i++) {
            y += coeffs[i] * Math.pow(x, degree - i);
        }
        curveX.push(x);
        curveY.push(y);
    }

    // ✅ Save chart instance
    nonlinearChart = new Chart(ctx, {
        type: 'scatter',
        data: {
            datasets: [
                {
                    label: 'Dataset Points',
                    data: xData.map((x, i) => ({x: x, y: yData[i]})),
                    backgroundColor: 'rgba(54, 162, 235, 0.6)',  // blue points
                    borderColor: 'rgba(54, 162, 235, 1)',
                    pointRadius: 4,
                    order: 3
                },
                {
                    label: `Best Polynomial (Degree ${bestModel.degree})`,
                    type:'line',
                    data: curveX.map((x,i)=>({x:x,y:curveY[i]})),
                    borderWidth:2,
                    borderColor: '#e74c3c',   // red line
                    fill:false,
                    order: 2
                },
                 {
                    label: 'Predicted Value',
                    type: 'scatter',
                    data: [{x: Number(predX), y: predY}],
                    pointRadius: 12,
                    pointHoverRadius: 14,
                    pointBorderWidth: 3,
                    backgroundColor: 'orange',
                    borderColor: 'black',
                    order: 0
                }
            ]
        },
        options:{responsive:true}
    });
}
