    const c1 = echarts.init(document.getElementById('chart_temp'));
    var option = {};
    c1.setOption(option);
    // sau khi đã khởi tạo chart
    const themeColors = c1.getOption().color; 
      c1.setOption({
        animation: false,          // thêm dòng này
        animationDuration: 0,
        title: {
          text: "Monitor Sensor Value ",
          left: 'center',
          top: 'top'
        },
        tooltip: {
          trigger: 'item',
          trigger: 'axis',
          axisPointer: {
            type: 'cross',
            label: {
              show: true,           // ✅ hiện nhãn như "129.15"
              fontWeight: 'bold',
              padding: [3, 6],
              borderRadius: 4
            },
            lineStyle: {
              type: 'dashed'
            }

          },
          formatter: function (params) {
            let result = `<b>${params[0].name}</b><br/>`;

            for (let i = 0; i < params.length; i++) {
              let unit = '';
              if (i === 0) {
                unit = '°C';
              } else if (i === 1) {
                unit = '%RH';
              } else {
                unit = 'Pa';
              }

              const p = params[i];
              result += `${p.marker} ${p.seriesName}: <b>${p.value.toFixed(2)}</b> ${unit} <br/>`;
            }

            return result;
          }
        },
        toolbox: {
          feature: {
            saveAsImage: {},
            dataView: { readOnly: false },
            magicType: {
              type: ['line', 'bar', 'stack']
            }
          },
          // right: "right",
          top: "top"
        },
        legend: {
          top: 'bottom',
          //   orient: "vertical"
        },
        axisPointer: {
          link: [
            {
              xAxisIndex: 'all'
            }
          ]
        },
        dataZoom: SampleOption.dataZoom,
        grid: SampleOption.grid,
        xAxis: [
          {
            gridIndex: 0,
            type: 'category',
            boundaryGap: false,
            axisLine: { onZero: true },
            data: X,
          },
          {
            gridIndex: 1,
            type: 'category',
            boundaryGap: false,
            axisLine: { onZero: true },
            data: X,
          },
          {
            gridIndex: 2,
            type: 'category',
            boundaryGap: false,
            axisLine: { onZero: true },
            data: X,
          }
        ],
        yAxis: [
          {
            gridIndex: 0,
            name: 'Temperature(°C)',
            type: 'value',
            max: 100.0
          },
          {
            gridIndex: 1,
            name: 'Humidity(%RH)',
            type: 'value',
            max: 100.0
          },
          {
            gridIndex: 2,
            name: 'Dif-Pressure(Pa)',
            type: 'value',
            max: 50.0
          }
        ],
        series: [
          {
            name: 'Temperature',
            type: 'line',
            areaStyle: {
              // color: "rgba(135, 51, 51, 1)",
              opacity: 0.2,
              origin: "auto"
            },
            xAxisIndex: 0,//
            yAxisIndex: 0,//
            symbolSize: 8,
            markPoint: {
              data: [
                { type: 'max', name: 'Max' },
                { type: 'min', name: 'Min' }
              ]
            },
            markLine: {
              label: { formatter: '{b}: {c}' }, 
              data: [
                { type: 'average', name: 'Avg' },
                { name: 'LoLimit', yAxis: 10.0 },
                { name: 'HiLimit', yAxis: 65.0 }
              ]
            },
            data: TEMP
          },
          {
            name: 'Humidity',
            type: 'line',
            areaStyle: {
              // color: "rgba(135, 51, 51, 1)",
              opacity: 0.2,
              origin: "auto"
            },
            xAxisIndex: 1,//
            yAxisIndex: 1,//
            symbolSize: 8,
            markPoint: {
              data: [
                { type: 'max', name: 'Max' },
                { type: 'min', name: 'Min' }
              ]
            },
            markLine: {
              label: { formatter: '{b}: {c}' }, 
              data: [
                { type: 'average', name: 'Avg' },
                { name: 'LoLimit', yAxis: 10.0 },
                { name: 'HiLimit', yAxis: 65.0 }
              ]
            },
            data: HUM
          },
          {
            name: 'DP-Pressure',
            type: 'line',
            areaStyle: {
              // color: "rgba(135, 51, 51, 1)",
              opacity: 0.2,
              origin: "auto"
            },
            xAxisIndex: 2,//
            yAxisIndex: 2,//
            symbolSize: 8,
            markPoint: {
              data: [
                { type: 'max', name: 'Max' },
                { type: 'min', name: 'Min' }
              ]
            },
            markLine: {
              label: { formatter: '{b}: {c}' }, 
              data: [
                { type: 'average', name: 'Avg' },
                { name: 'LoLimit', yAxis: 5.0 },
                { name: 'HiLimit', yAxis: 35.0 }
              ]
            },
            data: DP
          }
        ],
        visualMap: [
          {
            show: false,
            seriesIndex: 0,   // Temperature
            dimension: 1,     // theo trục Y
            pieces: [
              { lte: 10, color: '#e53935' },          // dưới LoLimit -> đỏ
              { gt: 10, lte: 65, color: themeColors[0] },  // an toàn -> xanh
              { gt: 65, color: '#e53935' }            // trên HiLimit -> đỏ
            ]
          },
          {
            show: false,
            seriesIndex: 1,   // Temperature
            dimension: 1,     // theo trục Y
            pieces: [
              { lte: 10, color: '#e53935' },          // dưới LoLimit -> đỏ
              { gt: 10, lte: 65, color: themeColors[1] },  // an toàn -> xanh
              { gt: 65, color: '#e53935' }            // trên HiLimit -> đỏ
            ]
          },
          {
            show: false,
            seriesIndex: 2,   // Temperature
            dimension: 1,     // theo trục Y
            pieces: [
              { lte: 5, color: '#e53935' },          // dưới LoLimit -> đỏ
              { gt: 5, lte: 35, color: themeColors[2] },  // an toàn -> xanh
              { gt: 35, color: '#e53935' }            // trên HiLimit -> đỏ
            ]
          }
        ]
      });


    // c1.on('finished', () => {
    //   requestAnimationFrame(() => { window._report_ready = true; }); 
    // });
    c1.on('finished', () => { 
        c1.resize();
        setTimeout(() => {
          window._report_ready = true;   // đánh dấu xong
        }, 500);
    });
    window.addEventListener('resize', function () {
      c1.resize();
    });