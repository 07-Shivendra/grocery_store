#include <iostream>
#include <cmath>
#include <iomanip>
#include <vector>
#include <string>
#include <sstream>

// Adapted from trading_simulator/simulator.cpp. Each close is a daily net unit price in paise.
struct MarketData {
    double closePrice;
};

// Algorithmic Indicator: Daily Moving Average (DMA)
std::vector<double> calculateDMA(const std::vector<MarketData>& data, int period) {
    std::vector<double> dma(data.size(), 0.0);
    double sum = 0.0;

    for (size_t i = 0; i < data.size(); ++i) {
        sum += data[i].closePrice;
        if (i >= static_cast<size_t>(period)) {
            sum -= data[i - period].closePrice;
            dma[i] = sum / period;
        } else if (i == static_cast<size_t>(period - 1)) {
            dma[i] = sum / period;
        }
    }
    return dma;
}

// Algorithmic Indicator: Relative Strength Index (RSI)
std::vector<double> calculateRSI(const std::vector<MarketData>& data, int period) {
    std::vector<double> rsi(data.size(), 0.0);
    if (data.size() < static_cast<size_t>(period) + 1) return rsi; // Not enough data

    double gain = 0.0, loss = 0.0;

    // Calculate initial average gain and loss
    for (int i = 1; i <= period; ++i) {
        double change = data[i].closePrice - data[i - 1].closePrice;
        if (change > 0) gain += change;
        else loss -= change; // Make loss positive
    }

    double avgGain = gain / period;
    double avgLoss = loss / period;

    // First RSI value
    if (avgLoss == 0) rsi[period] = avgGain == 0 ? 50.0 : 100.0;
    else {
        double rs = avgGain / avgLoss;
        rsi[period] = 100.0 - (100.0 / (1.0 + rs));
    }

    // Calculate smoothed RSI for the rest of the data
    for (size_t i = static_cast<size_t>(period) + 1; i < data.size(); ++i) {
        double change = data[i].closePrice - data[i - 1].closePrice;
        double currentGain = (change > 0) ? change : 0.0;
        double currentLoss = (change < 0) ? -change : 0.0;

        avgGain = ((avgGain * (period - 1)) + currentGain) / period;
        avgLoss = ((avgLoss * (period - 1)) + currentLoss) / period;

        if (avgLoss == 0) rsi[i] = avgGain == 0 ? 50.0 : 100.0;
        else {
            double rs = avgGain / avgLoss;
            rsi[i] = 100.0 - (100.0 / (1.0 + rs));
        }
    }
    return rsi;
}

// One series per line, oldest first. Score each day using only earlier closes.
int main() {
    std::string line;
    while (std::getline(std::cin, line)) {
        std::istringstream row(line);
        std::vector<MarketData> history;
        double price;
        while (row >> price) history.push_back({price});
        constexpr size_t window = 20, validation = 7;
        if (history.size() < window + validation) return 1;
        const auto dma = calculateDMA(history, window);
        const auto rsi = calculateRSI(history, 14);
        double dmaError = 0, lastError = 0;
        for (size_t i = history.size() - validation; i < history.size(); ++i) {
            const double actual = history[i].closePrice;
            dmaError += std::abs(actual - std::round(dma[i - 1]));
            lastError += std::abs(actual - history[i - 1].closePrice);
        }
        std::cout << std::setprecision(15) << dma.back() << ' ' << rsi.back()
                  << ' ' << dmaError << ' ' << lastError << '\n';
    }
}
