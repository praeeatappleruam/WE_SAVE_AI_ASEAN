/**
 * WE SAVE — Backend API Client
 * Calls Part 2 FastAPI backend for routes, alerts, SOS.
 */

const axios = require('axios');
const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: BACKEND_URL,
  timeout: 8000,
});

async function getRoute(userId) {
  try {
    const res = await api.get(`/api/route/${userId}`);
    return res.data;
  } catch (err) {
    console.error('getRoute error:', err.message);
    return null;
  }
}

async function getOfflinePackage(userId) {
  try {
    const res = await api.get(`/api/route/${userId}/offline-package`);
    return res.data;
  } catch (err) {
    return null;
  }
}

async function calculateAnonymousRoute(profile) {
  try {
    const res = await api.post('/api/route/calculate', profile);
    return res.data;
  } catch (err) {
    console.error('calculateRoute error:', err.message);
    return null;
  }
}

async function sendSOS(userId, lat, lon, message) {
  try {
    const res = await api.post('/api/alert/sos', {
      user_id: userId,
      lat: lat || 7.001,
      lon: lon || 100.470,
      message: message || 'SOS from LINE bot',
    });
    return res.data;
  } catch (err) {
    console.error('SOS error:', err.message);
    return { sos_id: 'SOS_OFFLINE', vulnerability_score: 85 };
  }
}

async function getDashboardSummary() {
  try {
    const res = await api.get('/api/dashboard/summary');
    return res.data;
  } catch (err) {
    return null;
  }
}

async function getNearestShelters() {
  try {
    const res = await api.get('/api/dashboard/shelters');
    return res.data;
  } catch (err) {
    return null;
  }
}

module.exports = {
  getRoute,
  getOfflinePackage,
  calculateAnonymousRoute,
  sendSOS,
  getDashboardSummary,
  getNearestShelters,
};
