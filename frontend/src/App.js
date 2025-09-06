import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import axios from 'axios';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
  PointElement,
  LineElement,
} from 'chart.js';
import { Bar, Doughnut, Line } from 'react-chartjs-2';
import './App.css';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
  PointElement,
  LineElement
);

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Timer Utility Functions
const calculateTimeRemaining = (targetDate) => {
  if (!targetDate) return null;
  
  const now = new Date().getTime();
  const target = new Date(targetDate).getTime();
  const difference = target - now;
  
  if (difference <= 0) {
    return { isOverdue: true, display: 'Overdue', timeLeft: 0 };
  }
  
  const days = Math.floor(difference / (1000 * 60 * 60 * 24));
  const hours = Math.floor((difference % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
  const minutes = Math.floor((difference % (1000 * 60 * 60)) / (1000 * 60));
  const seconds = Math.floor((difference % (1000 * 60)) / 1000);
  
  let display = '';
  if (days > 0) display += `${days}d `;
  if (hours > 0) display += `${hours}h `;
  if (days === 0 && hours < 2) display += `${minutes}m `;
  if (days === 0 && hours === 0 && minutes < 10) display += `${seconds}s`;
  
  const urgencyLevel = getUrgencyLevel(days, hours, minutes);
  
  return {
    isOverdue: false,
    display: display.trim() || 'Due now',
    timeLeft: difference,
    days,
    hours,
    minutes,
    seconds,
    urgencyLevel
  };
};

const getUrgencyLevel = (days, hours, minutes) => {
  if (days === 0 && hours === 0 && minutes <= 30) return 'critical';
  if (days === 0 && hours <= 2) return 'urgent';
  if (days === 0 && hours <= 8) return 'warning';
  if (days <= 1) return 'soon';
  return 'normal';
};

// Countdown Timer Component
const CountdownTimer = ({ dueDate, className = "", prefix = "Due in: " }) => {
  const [timeRemaining, setTimeRemaining] = useState(null);

  useEffect(() => {
    if (!dueDate) return;

    const updateTimer = () => {
      const remaining = calculateTimeRemaining(dueDate);
      setTimeRemaining(remaining);
    };

    updateTimer(); // Initial update
    const interval = setInterval(updateTimer, 1000); // Update every second

    return () => clearInterval(interval);
  }, [dueDate]);

  if (!timeRemaining) return null;

  const getTimerStyle = () => {
    if (timeRemaining.isOverdue) {
      return 'text-red-600 bg-red-100 border-red-200 animate-pulse';
    }
    
    switch (timeRemaining.urgencyLevel) {
      case 'critical':
        return 'text-red-700 bg-red-100 border-red-300 animate-pulse';
      case 'urgent':
        return 'text-red-600 bg-red-50 border-red-200';
      case 'warning':
        return 'text-orange-600 bg-orange-50 border-orange-200';
      case 'soon':
        return 'text-yellow-600 bg-yellow-50 border-yellow-200';
      default:
        return 'text-green-600 bg-green-50 border-green-200';
    }
  };

  const getTimerIcon = () => {
    if (timeRemaining.isOverdue) return '⏰';
    
    switch (timeRemaining.urgencyLevel) {
      case 'critical': return '🚨';
      case 'urgent': return '⚡';
      case 'warning': return '⚠️';
      case 'soon': return '🕐';
      default: return '✅';
    }
  };

  return (
    <div className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-semibold border ${getTimerStyle()} ${className}`}>
      <span className="mr-1">{getTimerIcon()}</span>
      <span>
        {timeRemaining.isOverdue ? 'Overdue!' : `${prefix}${timeRemaining.display}`}
      </span>
    </div>
  );
};

// Reminder Countdown Component
const ReminderCountdown = ({ lastReminderSent, reminderInterval = 24 }) => {
  const [nextReminderTime, setNextReminderTime] = useState(null);
  const [timeUntilReminder, setTimeUntilReminder] = useState(null);

  useEffect(() => {
    if (!lastReminderSent) {
      // If no reminder sent yet, next reminder is in 1 hour
      const nextTime = new Date(Date.now() + (1 * 60 * 60 * 1000));
      setNextReminderTime(nextTime);
    } else {
      // Next reminder is reminderInterval hours after last reminder
      const lastTime = new Date(lastReminderSent);
      const nextTime = new Date(lastTime.getTime() + (reminderInterval * 60 * 60 * 1000));
      setNextReminderTime(nextTime);
    }
  }, [lastReminderSent, reminderInterval]);

  useEffect(() => {
    if (!nextReminderTime) return;

    const updateReminderTimer = () => {
      const remaining = calculateTimeRemaining(nextReminderTime);
      setTimeUntilReminder(remaining);
    };

    updateReminderTimer();
    const interval = setInterval(updateReminderTimer, 1000);

    return () => clearInterval(interval);
  }, [nextReminderTime]);

  if (!timeUntilReminder) return null;

  if (timeUntilReminder.isOverdue) {
    return (
      <div className="inline-flex items-center px-2 py-1 rounded-full text-xs font-semibold bg-blue-100 text-blue-700 border border-blue-200">
        <span className="mr-1">📬</span>
        <span>Reminder ready</span>
      </div>
    );
  }

  return (
    <div className="inline-flex items-center px-2 py-1 rounded-full text-xs font-semibold bg-blue-50 text-blue-600 border border-blue-200">
      <span className="mr-1">⏳</span>
      <span>Next reminder: {timeUntilReminder.display}</span>
    </div>
  );
};

// Configure axios default headers
axios.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Login Component
const Login = ({ onLogin }) => {
  const [credentials, setCredentials] = useState({ username: '', password: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const response = await axios.post(`${API}/auth/login`, credentials);
      localStorage.setItem('token', response.data.access_token);
      localStorage.setItem('user', JSON.stringify(response.data.user));
      onLogin(response.data.user);
    } catch (error) {
      setError(error.response?.data?.detail || 'Login failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-900 via-blue-900 to-purple-900 flex items-center justify-center p-4">
      <div className="bg-white/95 backdrop-blur-sm rounded-3xl shadow-2xl p-8 w-full max-w-md border border-white/20">
        <div className="text-center mb-8">
          <div className="w-16 h-16 bg-gradient-to-r from-blue-600 to-purple-600 rounded-2xl mx-auto mb-4 flex items-center justify-center">
            <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v10a2 2 0 002 2h8a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
            </svg>
          </div>
          <h1 className="text-3xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 bg-clip-text text-transparent mb-2">
            TaskFlow Pro
          </h1>
          <p className="text-gray-600">Welcome back! Please sign in to continue</p>
        </div>
        
        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              Username
            </label>
            <input
              type="text"
              required
              value={credentials.username}
              onChange={(e) => setCredentials({...credentials, username: e.target.value})}
              className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200 bg-gray-50 focus:bg-white"
              placeholder="Enter your username"
            />
          </div>
          
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              Password
            </label>
            <input
              type="password"
              required
              value={credentials.password}
              onChange={(e) => setCredentials({...credentials, password: e.target.value})}
              className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200 bg-gray-50 focus:bg-white"
              placeholder="Enter your password"
            />
          </div>

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white font-semibold py-3 px-4 rounded-xl transition duration-200 disabled:opacity-50 shadow-lg hover:shadow-xl"
          >
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <div className="mt-8 text-center">
          <div className="text-sm font-semibold text-gray-700 mb-4">Demo Accounts:</div>
          <div className="space-y-3">
            <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-xl p-3">
              <div className="text-xs font-semibold text-blue-700">Admin</div>
              <div className="text-xs text-blue-600">admin / admin123</div>
            </div>
            <div className="bg-gradient-to-r from-green-50 to-emerald-50 rounded-xl p-3">
              <div className="text-xs font-semibold text-green-700">Manager</div>
              <div className="text-xs text-green-600">manager / manager123</div>
            </div>
            <div className="bg-gradient-to-r from-purple-50 to-pink-50 rounded-xl p-3">
              <div className="text-xs font-semibold text-purple-700">Member</div>
              <div className="text-xs text-purple-600">member / member123</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

// Navigation Component
const Navigation = ({ user, currentView, onViewChange }) => {
  const [isMenuOpen, setIsMenuOpen] = useState(false);

  const getMenuItems = () => {
    const baseItems = [
      { id: 'dashboard', name: 'Dashboard', icon: '🏠' }
    ];

    if (user.role === 'admin') {
      return [
        ...baseItems,
        { id: 'users', name: 'Users', icon: '👥' },
        { id: 'projects', name: 'Projects', icon: '📁' },
        { id: 'tasks', name: 'Tasks', icon: '✅' },
        { id: 'analytics', name: 'Analytics', icon: '📊' },
        { id: 'settings', name: 'Settings', icon: '⚙️' }
      ];
    } else if (user.role === 'project_manager') {
      return [
        ...baseItems,
        { id: 'projects', name: 'My Projects', icon: '📁' },
        { id: 'tasks', name: 'Team Tasks', icon: '✅' },
        { id: 'analytics', name: 'Analytics', icon: '📊' }
      ];
    } else {
      return [
        ...baseItems,
        { id: 'tasks', name: 'My Tasks', icon: '✅' },
        { id: 'profile', name: 'Profile', icon: '👤' }
      ];
    }
  };

  return (
    <nav className="bg-white/95 backdrop-blur-sm shadow-lg border-b border-gray-100">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          <div className="flex items-center space-x-8">
            <div className="flex items-center space-x-3">
              <div className="w-8 h-8 bg-gradient-to-r from-blue-600 to-purple-600 rounded-lg flex items-center justify-center">
                <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v10a2 2 0 002 2h8a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
                </svg>
              </div>
              <h1 className="text-xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 bg-clip-text text-transparent">
                TaskFlow Pro
              </h1>
            </div>

            {/* Desktop Navigation */}
            <div className="hidden md:flex space-x-1">
              {getMenuItems().map((item) => (
                <button
                  key={item.id}
                  onClick={() => onViewChange(item.id)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors duration-200 flex items-center space-x-2 ${
                    currentView === item.id
                      ? 'bg-blue-100 text-blue-700'
                      : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                  }`}
                >
                  <span>{item.icon}</span>
                  <span>{item.name}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="flex items-center space-x-4">
            {/* Profile Dropdown */}
            <div className="relative">
              <button
                onClick={() => setIsMenuOpen(!isMenuOpen)}
                className="flex items-center space-x-3 text-sm rounded-lg p-2 hover:bg-gray-100 transition-colors duration-200"
              >
                <div className={`w-8 h-8 rounded-full flex items-center justify-center text-white font-semibold text-sm ${
                  user.role === 'admin' ? 'bg-blue-500' :
                  user.role === 'project_manager' ? 'bg-green-500' :
                  'bg-purple-500'
                }`}>
                  {user.full_name.charAt(0)}
                </div>
                <div className="hidden md:block text-left">
                  <div className="text-sm font-semibold text-gray-900">{user.full_name}</div>
                  <div className="text-xs text-gray-500 capitalize">{user.role.replace('_', ' ')}</div>
                </div>
                <svg className="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </button>

              {isMenuOpen && (
                <div className="absolute right-0 mt-2 w-48 bg-white rounded-lg shadow-lg border border-gray-100 z-50">
                  <div className="py-2">
                    <button
                      onClick={() => {
                        onViewChange('profile');
                        setIsMenuOpen(false);
                      }}
                      className="block w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-100 transition-colors duration-200"
                    >
                      👤 My Profile
                    </button>
                    <button
                      onClick={() => {
                        onViewChange('settings');
                        setIsMenuOpen(false);
                      }}
                      className="block w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-100 transition-colors duration-200"
                    >
                      ⚙️ Settings
                    </button>
                    <hr className="my-2" />
                    <button
                      onClick={() => {
                        localStorage.removeItem('token');
                        localStorage.removeItem('user');
                        window.location.reload();
                      }}
                      className="block w-full text-left px-4 py-2 text-sm text-red-600 hover:bg-red-50 transition-colors duration-200"
                    >
                      🚪 Logout
                    </button>
                  </div>
                </div>
              )}
            </div>

            {/* Mobile menu button */}
            <button
              onClick={() => setIsMenuOpen(!isMenuOpen)}
              className="md:hidden p-2 rounded-lg text-gray-600 hover:text-gray-900 hover:bg-gray-100"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>
          </div>
        </div>

        {/* Mobile Navigation */}
        {isMenuOpen && (
          <div className="md:hidden border-t border-gray-100 py-2">
            {getMenuItems().map((item) => (
              <button
                key={item.id}
                onClick={() => {
                  onViewChange(item.id);
                  setIsMenuOpen(false);
                }}
                className={`block w-full text-left px-4 py-3 text-sm font-medium transition-colors duration-200 flex items-center space-x-2 ${
                  currentView === item.id
                    ? 'bg-blue-100 text-blue-700'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                }`}
              >
                <span>{item.icon}</span>
                <span>{item.name}</span>
              </button>
            ))}
          </div>
        )}
      </div>
    </nav>
  );
};

// Progress Bar Component
const ProgressBar = ({ percentage, color = 'blue', label }) => {
  return (
    <div className="w-full">
      {label && <div className="flex justify-between text-sm font-medium text-gray-700 mb-2">
        <span>{label}</span>
        <span>{percentage}%</span>
      </div>}
      <div className="w-full bg-gray-200 rounded-full h-3">
        <div
          className={`bg-gradient-to-r from-${color}-500 to-${color}-600 h-3 rounded-full transition-all duration-500`}
          style={{ width: `${percentage}%` }}
        ></div>
      </div>
    </div>
  );
};

// Weekly Performance Chart
const WeeklyPerformanceChart = ({ weeklyData }) => {
  const data = {
    labels: weeklyData.map(week => {
      const date = new Date(week.week_start);
      return `${date.getMonth() + 1}/${date.getDate()}`;
    }),
    datasets: [
      {
        label: 'Tasks Created',
        data: weeklyData.map(week => week.tasks_created),
        backgroundColor: 'rgba(59, 130, 246, 0.5)',
        borderColor: 'rgb(59, 130, 246)',
        borderWidth: 2,
      },
      {
        label: 'Tasks Completed',
        data: weeklyData.map(week => week.tasks_completed),
        backgroundColor: 'rgba(16, 185, 129, 0.5)',
        borderColor: 'rgb(16, 185, 129)',
        borderWidth: 2,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top',
      },
      title: {
        display: true,
        text: 'Weekly Performance Trend',
      },
    },
    scales: {
      y: {
        beginAtZero: true,
        grid: {
          color: '#F3F4F6',
        }
      },
      x: {
        grid: {
          display: false,
        }
      }
    },
  };

  return <Line data={data} options={options} />;
};

// Monthly Performance Chart
const MonthlyPerformanceChart = ({ monthlyData }) => {
  const data = {
    labels: monthlyData.map(month => {
      const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                         'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
      return `${monthNames[month.month - 1]} ${month.year}`;
    }),
    datasets: [
      {
        label: 'Productivity Score',
        data: monthlyData.map(month => month.productivity_score),
        backgroundColor: 'rgba(147, 51, 234, 0.5)',
        borderColor: 'rgb(147, 51, 234)',
        borderWidth: 2,
        fill: true,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top',
      },
      title: {
        display: true,
        text: 'Monthly Productivity Score',
      },
    },
    scales: {
      y: {
        beginAtZero: true,
        max: 100,
        grid: {
          color: '#F3F4F6',
        }
      },
      x: {
        grid: {
          display: false,
        }
      }
    },
  };

  return <Line data={data} options={options} />;
};

// Chart Components
const TaskStatusChart = ({ tasks }) => {
  const statusCounts = tasks.reduce((acc, task) => {
    acc[task.status] = (acc[task.status] || 0) + 1;
    return acc;
  }, {});

  const data = {
    labels: ['To Do', 'In Progress', 'Completed', 'Blocked'],
    datasets: [
      {
        data: [
          statusCounts.to_do || 0,
          statusCounts.in_progress || 0,
          statusCounts.completed || 0,
          statusCounts.blocked || 0
        ],
        backgroundColor: [
          '#94A3B8',
          '#3B82F6',
          '#10B981',
          '#EF4444'
        ],
        borderWidth: 0,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'bottom',
        labels: {
          usePointStyle: true,
          padding: 20,
        }
      },
    },
  };

  return <Doughnut data={data} options={options} />;
};

const PriorityChart = ({ tasks }) => {
  const priorityCounts = tasks.reduce((acc, task) => {
    acc[task.priority] = (acc[task.priority] || 0) + 1;
    return acc;
  }, {});

  const data = {
    labels: ['Low', 'Medium', 'High', 'Urgent'],
    datasets: [
      {
        label: 'Tasks by Priority',
        data: [
          priorityCounts.low || 0,
          priorityCounts.medium || 0,
          priorityCounts.high || 0,
          priorityCounts.urgent || 0
        ],
        backgroundColor: [
          '#10B981',
          '#F59E0B',
          '#EF4444',
          '#DC2626'
        ],
        borderRadius: 8,
        borderSkipped: false,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        display: false,
      },
    },
    scales: {
      y: {
        beginAtZero: true,
        grid: {
          color: '#F3F4F6',
        }
      },
      x: {
        grid: {
          display: false,
        }
      }
    },
  };

  return <Bar data={data} options={options} />;
};

// User Management Modal (Admin Only)
const UserModal = ({ isOpen, onClose, onUserSaved, user = null }) => {
  const [userData, setUserData] = useState({
    username: '',
    email: '',
    password: '',
    role: 'team_member',
    full_name: '',
    phone_number: ''
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (user) {
      setUserData({
        username: user.username || '',
        email: user.email || '',
        password: '', // Don't prefill password
        role: user.role || 'team_member',
        full_name: user.full_name || '',
        phone_number: user.phone_number || ''
      });
    } else {
      setUserData({
        username: '',
        email: '',
        password: '',
        role: 'team_member',
        full_name: '',
        phone_number: ''
      });
    }
  }, [user, isOpen]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      if (user) {
        await axios.put(`${API}/users/${user.id}`, userData);
      } else {
        await axios.post(`${API}/users`, userData);
      }
      
      onUserSaved();
      onClose();
    } catch (error) {
      setError(error.response?.data?.detail || `Failed to ${user ? 'update' : 'create'} user`);
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm overflow-y-auto h-full w-full z-50">
      <div className="relative top-20 mx-auto p-8 border w-full max-w-2xl shadow-2xl rounded-2xl bg-white">
        <div className="flex justify-between items-center mb-6">
          <h3 className="text-2xl font-bold text-gray-900">
            {user ? 'Edit User' : 'Create New User'}
          </h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 p-2 hover:bg-gray-100 rounded-lg transition duration-200">
            <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Username</label>
              <input
                type="text"
                required
                value={userData.username}
                onChange={(e) => setUserData({...userData, username: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                placeholder="Enter username"
              />
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Full Name</label>
              <input
                type="text"
                required
                value={userData.full_name}
                onChange={(e) => setUserData({...userData, full_name: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                placeholder="Enter full name"
              />
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Email</label>
              <input
                type="email"
                required
                value={userData.email}
                onChange={(e) => setUserData({...userData, email: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                placeholder="Enter email address"
              />
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Phone Number</label>
              <input
                type="tel"
                value={userData.phone_number}
                onChange={(e) => setUserData({...userData, phone_number: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                placeholder="Enter phone number (for WhatsApp)"
              />
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Role</label>
              <select
                required
                value={userData.role}
                onChange={(e) => setUserData({...userData, role: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
              >
                <option value="team_member">Team Member</option>
                <option value="project_manager">Project Manager</option>
                <option value="admin">Admin</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">
                Password {user && '(leave blank to keep current)'}
              </label>
              <input
                type="password"
                required={!user}
                value={userData.password}
                onChange={(e) => setUserData({...userData, password: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                placeholder={user ? "Enter new password (optional)" : "Enter password"}
              />
            </div>
          </div>

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl">
              {error}
            </div>
          )}

          <div className="flex justify-end space-x-4 pt-6 border-t border-gray-100">
            <button
              type="button"
              onClick={onClose}
              className="px-6 py-3 border border-gray-300 rounded-xl text-gray-700 hover:bg-gray-50 font-medium transition duration-200"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl hover:from-blue-700 hover:to-purple-700 disabled:opacity-50 font-medium transition duration-200"
            >
              {loading ? `${user ? 'Updating' : 'Creating'}...` : `${user ? 'Update' : 'Create'} User`}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Project Management Modal
const ProjectModal = ({ isOpen, onClose, onProjectSaved, project = null, projectManagers, teamMembers }) => {
  const [projectData, setProjectData] = useState({
    name: '',
    description: '',
    manager_id: '',
    deadline: ''
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (project) {
      setProjectData({
        name: project.name || '',
        description: project.description || '',
        manager_id: project.manager_id || '',
        deadline: project.deadline ? new Date(project.deadline).toISOString().slice(0, 16) : ''
      });
    } else {
      setProjectData({
        name: '',
        description: '',
        manager_id: '',
        deadline: ''
      });
    }
  }, [project, isOpen]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const submitData = { ...projectData };
      if (submitData.deadline) {
        submitData.deadline = new Date(submitData.deadline).toISOString();
      } else {
        delete submitData.deadline;
      }

      if (project) {
        await axios.put(`${API}/projects/${project.id}`, submitData);
      } else {
        await axios.post(`${API}/projects`, submitData);
      }
      
      onProjectSaved();
      onClose();
    } catch (error) {
      setError(error.response?.data?.detail || `Failed to ${project ? 'update' : 'create'} project`);
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm overflow-y-auto h-full w-full z-50">
      <div className="relative top-20 mx-auto p-8 border w-full max-w-2xl shadow-2xl rounded-2xl bg-white">
        <div className="flex justify-between items-center mb-6">
          <h3 className="text-2xl font-bold text-gray-900">
            {project ? 'Edit Project' : 'Create New Project'}
          </h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 p-2 hover:bg-gray-100 rounded-lg transition duration-200">
            <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="md:col-span-2">
              <label className="block text-sm font-semibold text-gray-700 mb-2">Project Name</label>
              <input
                type="text"
                required
                value={projectData.name}
                onChange={(e) => setProjectData({...projectData, name: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                placeholder="Enter project name"
              />
            </div>

            <div className="md:col-span-2">
              <label className="block text-sm font-semibold text-gray-700 mb-2">Description</label>
              <textarea
                required
                value={projectData.description}
                onChange={(e) => setProjectData({...projectData, description: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                rows="3"
                placeholder="Describe the project..."
              />
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Project Manager</label>
              <select
                required
                value={projectData.manager_id}
                onChange={(e) => setProjectData({...projectData, manager_id: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
              >
                <option value="">Select Manager</option>
                {projectManagers.map(manager => (
                  <option key={manager.id} value={manager.id}>{manager.full_name}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Deadline</label>
              <input
                type="datetime-local"
                value={projectData.deadline}
                onChange={(e) => setProjectData({...projectData, deadline: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
              />
            </div>
          </div>

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl">
              {error}
            </div>
          )}

          <div className="flex justify-end space-x-4 pt-6 border-t border-gray-100">
            <button
              type="button"
              onClick={onClose}
              className="px-6 py-3 border border-gray-300 rounded-xl text-gray-700 hover:bg-gray-50 font-medium transition duration-200"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl hover:from-blue-700 hover:to-purple-700 disabled:opacity-50 font-medium transition duration-200"
            >
              {loading ? `${project ? 'Updating' : 'Creating'}...` : `${project ? 'Update' : 'Create'} Project`}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Task Creation Modal
const TaskCreateModal = ({ isOpen, onClose, onTaskCreated, projects, teamMembers }) => {
  const [taskData, setTaskData] = useState({
    title: '',
    description: '',
    project_id: '',
    assigned_to: '',
    priority: 'medium',
    due_date: ''
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const submitData = { ...taskData };
      if (submitData.due_date) {
        submitData.due_date = new Date(submitData.due_date).toISOString();
      } else {
        delete submitData.due_date;
      }

      await axios.post(`${API}/tasks`, submitData);
      onTaskCreated();
      onClose();
      setTaskData({
        title: '',
        description: '',
        project_id: '',
        assigned_to: '',
        priority: 'medium',
        due_date: ''
      });
    } catch (error) {
      setError(error.response?.data?.detail || 'Failed to create task');
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm overflow-y-auto h-full w-full z-50">
      <div className="relative top-20 mx-auto p-8 border w-full max-w-2xl shadow-2xl rounded-2xl bg-white">
        <div className="flex justify-between items-center mb-6">
          <h3 className="text-2xl font-bold text-gray-900">Create New Task</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 p-2 hover:bg-gray-100 rounded-lg transition duration-200">
            <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="md:col-span-2">
              <label className="block text-sm font-semibold text-gray-700 mb-2">Task Title</label>
              <input
                type="text"
                required
                value={taskData.title}
                onChange={(e) => setTaskData({...taskData, title: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                placeholder="Enter task title"
              />
            </div>

            <div className="md:col-span-2">
              <label className="block text-sm font-semibold text-gray-700 mb-2">Description</label>
              <textarea
                required
                value={taskData.description}
                onChange={(e) => setTaskData({...taskData, description: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                rows="3"
                placeholder="Describe the task..."
              />
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Project</label>
              <select
                required
                value={taskData.project_id}
                onChange={(e) => setTaskData({...taskData, project_id: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
              >
                <option value="">Select Project</option>
                {projects.map(project => (
                  <option key={project.id} value={project.id}>{project.name}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Assign To</label>  
              <select
                required
                value={taskData.assigned_to}
                onChange={(e) => setTaskData({...taskData, assigned_to: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
              >
                <option value="">Select Team Member</option>
                {teamMembers.map(member => (
                  <option key={member.id} value={member.id}>{member.full_name}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Priority</label>
              <select
                value={taskData.priority}
                onChange={(e) => setTaskData({...taskData, priority: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Due Date</label>
              <input
                type="datetime-local"
                value={taskData.due_date}
                onChange={(e) => setTaskData({...taskData, due_date: e.target.value})}
                className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
              />
            </div>
          </div>

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl">
              {error}
            </div>
          )}

          <div className="flex justify-end space-x-4 pt-6 border-t border-gray-100">
            <button
              type="button"
              onClick={onClose}
              className="px-6 py-3 border border-gray-300 rounded-xl text-gray-700 hover:bg-gray-50 font-medium transition duration-200"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl hover:from-blue-700 hover:to-purple-700 disabled:opacity-50 font-medium transition duration-200"
            >
              {loading ? 'Creating...' : 'Create Task'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Enhanced Reminder Modal with Notification Options
const ReminderModal = ({ isOpen, onClose, task }) => {
  const [message, setMessage] = useState('');
  const [sendEmail, setSendEmail] = useState(true);
  const [sendWhatsApp, setSendWhatsApp] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      await axios.post(`${API}/tasks/${task.id}/reminders`, { 
        message,
        send_email: sendEmail,
        send_whatsapp: sendWhatsApp
      });
      onClose();
      setMessage('');
      setSendEmail(true);
      setSendWhatsApp(false);
      alert('Reminder sent successfully! 📧📱');
    } catch (error) {
      setError(error.response?.data?.detail || 'Failed to send reminder');
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm overflow-y-auto h-full w-full z-50">
      <div className="relative top-20 mx-auto p-8 border w-full max-w-md shadow-2xl rounded-2xl bg-white">
        <div className="flex justify-between items-center mb-6">
          <h3 className="text-xl font-bold text-gray-900">Send Task Reminder</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 p-2 hover:bg-gray-100 rounded-lg transition duration-200">
            <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="mb-6 p-4 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-xl border border-blue-100">
          <h4 className="font-semibold text-gray-900 mb-1">{task.title}</h4>
          <p className="text-sm text-gray-600">{task.description}</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              Reminder Message
            </label>
            <textarea
              required
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
              rows="4"
              placeholder="Please complete this task by the due date..."
            />
          </div>

          <div className="space-y-4">
            <h4 className="text-sm font-semibold text-gray-700">Notification Options:</h4>
            
            <div className="flex items-center space-x-3">
              <input
                type="checkbox"
                id="sendEmail"
                checked={sendEmail}
                onChange={(e) => setSendEmail(e.target.checked)}
                className="w-4 h-4 text-blue-600 bg-gray-100 border-gray-300 rounded focus:ring-blue-500"
              />
              <label htmlFor="sendEmail" className="flex items-center text-sm text-gray-700">
                <span className="mr-2">📧</span>
                Send Email Notification
              </label>
            </div>

            <div className="flex items-center space-x-3">
              <input
                type="checkbox"
                id="sendWhatsApp"
                checked={sendWhatsApp}
                onChange={(e) => setSendWhatsApp(e.target.checked)}
                className="w-4 h-4 text-green-600 bg-gray-100 border-gray-300 rounded focus:ring-green-500"
              />
              <label htmlFor="sendWhatsApp" className="flex items-center text-sm text-gray-700">
                <span className="mr-2">📱</span>
                Send WhatsApp Notification
              </label>
            </div>

            <div className="text-xs text-gray-500 bg-gray-50 p-3 rounded-lg">
              💡 Tip: WhatsApp notifications require the user to have a phone number in their profile
            </div>
          </div>

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl">
              {error}
            </div>
          )}

          <div className="flex justify-end space-x-3 pt-4">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 border border-gray-300 rounded-xl text-gray-700 hover:bg-gray-50 font-medium transition duration-200"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading || (!sendEmail && !sendWhatsApp)}
              className="px-4 py-2 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl hover:from-blue-700 hover:to-purple-700 disabled:opacity-50 font-medium transition duration-200"
            >
              {loading ? 'Sending...' : 'Send Reminder'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Project Create Modal Component
const ProjectCreateModal = ({ isOpen, onClose, onProjectCreated, teamMembers, user }) => {
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    deadline: '',
    team_members: []
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const projectData = {
        name: formData.name,
        description: formData.description,
        deadline: formData.deadline || null,
        team_members: formData.team_members
      };

      await axios.post(`${API}/projects`, projectData);
      onProjectCreated();
    } catch (error) {
      setError(error.response?.data?.detail || 'Failed to create project');
    } finally {
      setLoading(false);
    }
  };

  const handleTeamMemberToggle = (memberId) => {
    setFormData(prev => ({
      ...prev,
      team_members: prev.team_members.includes(memberId)
        ? prev.team_members.filter(id => id !== memberId)
        : [...prev.team_members, memberId]
    }));
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-2xl shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <div className="p-6 border-b border-gray-200">
          <div className="flex justify-between items-center">
            <h3 className="text-2xl font-bold text-gray-900">Create New Project</h3>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-600 text-2xl"
            >
              ×
            </button>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl">
              ❌ {error}
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Project Name *
            </label>
            <input
              type="text"
              required
              value={formData.name}
              onChange={(e) => setFormData({...formData, name: e.target.value})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              placeholder="Enter project name"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Description *
            </label>
            <textarea
              required
              value={formData.description}
              onChange={(e) => setFormData({...formData, description: e.target.value})}
              rows={4}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              placeholder="Describe your project"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Deadline (Optional)
            </label>
            <input
              type="date"
              value={formData.deadline}
              onChange={(e) => setFormData({...formData, deadline: e.target.value})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Team Members
            </label>
            <div className="max-h-40 overflow-y-auto border border-gray-300 rounded-lg p-3 space-y-2">
              {teamMembers.length === 0 ? (
                <p className="text-gray-500 text-sm">No team members available</p>
              ) : (
                teamMembers.map((member) => (
                  <label key={member.id} className="flex items-center space-x-3">
                    <input
                      type="checkbox"
                      checked={formData.team_members.includes(member.id)}
                      onChange={() => handleTeamMemberToggle(member.id)}
                      className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                    />
                    <div className="flex-1">
                      <div className="text-sm font-medium text-gray-900">{member.full_name}</div>
                      <div className="text-xs text-gray-500">{member.email}</div>
                    </div>
                  </label>
                ))
              )}
            </div>
          </div>

          <div className="flex justify-end space-x-3 pt-4">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200 font-medium"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-6 py-2 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-lg hover:from-blue-700 hover:to-purple-700 font-medium disabled:opacity-50"
            >
              {loading ? 'Creating...' : 'Create Project'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Project Edit Modal Component
const ProjectEditModal = ({ isOpen, project, onClose, onProjectUpdated, teamMembers, user }) => {
  const [formData, setFormData] = useState({
    name: project?.name || '',
    description: project?.description || '',
    deadline: project?.deadline ? new Date(project.deadline).toISOString().split('T')[0] : '',
    team_members: project?.team_members || []
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (project) {
      setFormData({
        name: project.name,
        description: project.description,
        deadline: project.deadline ? new Date(project.deadline).toISOString().split('T')[0] : '',
        team_members: project.team_members || []
      });
    }
  }, [project]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const projectData = {
        name: formData.name,
        description: formData.description,
        deadline: formData.deadline || null,
        team_members: formData.team_members
      };

      await axios.put(`${API}/projects/${project.id}`, projectData);
      onProjectUpdated();
    } catch (error) {
      setError(error.response?.data?.detail || 'Failed to update project');
    } finally {
      setLoading(false);
    }
  };

  const handleTeamMemberToggle = (memberId) => {
    setFormData(prev => ({
      ...prev,
      team_members: prev.team_members.includes(memberId)
        ? prev.team_members.filter(id => id !== memberId)
        : [...prev.team_members, memberId]
    }));
  };

  if (!isOpen || !project) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-2xl shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <div className="p-6 border-b border-gray-200">
          <div className="flex justify-between items-center">
            <h3 className="text-2xl font-bold text-gray-900">Edit Project</h3>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-600 text-2xl"
            >
              ×
            </button>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl">
              ❌ {error}
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Project Name *
            </label>
            <input
              type="text"
              required
              value={formData.name}
              onChange={(e) => setFormData({...formData, name: e.target.value})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              placeholder="Enter project name"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Description *
            </label>
            <textarea
              required
              value={formData.description}
              onChange={(e) => setFormData({...formData, description: e.target.value})}
              rows={4}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              placeholder="Describe your project"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Deadline (Optional)
            </label>
            <input
              type="date"
              value={formData.deadline}
              onChange={(e) => setFormData({...formData, deadline: e.target.value})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Team Members
            </label>
            <div className="max-h-40 overflow-y-auto border border-gray-300 rounded-lg p-3 space-y-2">
              {teamMembers.length === 0 ? (
                <p className="text-gray-500 text-sm">No team members available</p>
              ) : (
                teamMembers.map((member) => (
                  <label key={member.id} className="flex items-center space-x-3">
                    <input
                      type="checkbox"
                      checked={formData.team_members.includes(member.id)}
                      onChange={() => handleTeamMemberToggle(member.id)}
                      className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                    />
                    <div className="flex-1">
                      <div className="text-sm font-medium text-gray-900">{member.full_name}</div>
                      <div className="text-xs text-gray-500">{member.email}</div>
                    </div>
                  </label>
                ))
              )}
            </div>
          </div>

          <div className="flex justify-end space-x-3 pt-4">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200 font-medium"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-6 py-2 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-lg hover:from-blue-700 hover:to-purple-700 font-medium disabled:opacity-50"
            >
              {loading ? 'Updating...' : 'Update Project'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Profile Update Component
const ProfileView = ({ user, onProfileUpdate }) => {
  const [profileData, setProfileData] = useState({
    username: user.username || '',
    email: user.email || '',
    full_name: user.full_name || '',
    phone_number: user.phone_number || '',
    current_password: '',
    new_password: '',
    confirm_password: ''
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setSuccess('');

    try {
      // Validate passwords if changing
      if (profileData.new_password && profileData.new_password !== profileData.confirm_password) {
        setError('New passwords do not match');
        setLoading(false);
        return;
      }

      const updateData = {
        username: profileData.username,
        email: profileData.email,
        full_name: profileData.full_name,
        phone_number: profileData.phone_number,
        role: user.role  // Include user's current role
      };

      // Only include password if provided
      if (profileData.new_password && profileData.new_password.trim() !== '') {
        updateData.password = profileData.new_password;
      }

      await axios.put(`${API}/users/me`, updateData);
      
      // Update local user data
      const updatedUser = { ...user, ...updateData };
      localStorage.setItem('user', JSON.stringify(updatedUser));
      onProfileUpdate(updatedUser);
      
      setSuccess('Profile updated successfully!');
      setProfileData({
        ...profileData,
        current_password: '',
        new_password: '',
        confirm_password: ''
      });
    } catch (error) {
      // Handle different types of errors from the backend
      let errorMessage = 'Failed to update profile';
      
      if (error.response?.data) {
        const errorData = error.response.data;
        
        // Handle FastAPI validation errors (422 status)
        if (error.response.status === 422 && errorData.detail && Array.isArray(errorData.detail)) {
          // Extract first validation error message
          const firstError = errorData.detail[0];
          errorMessage = `Validation error: ${firstError.msg}`;
        } 
        // Handle single error message
        else if (typeof errorData.detail === 'string') {
          errorMessage = errorData.detail;
        }
        // Handle error object with message
        else if (errorData.message) {
          errorMessage = errorData.message;
        }
      }
      
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
      <div className="max-w-4xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
        <div className="mb-8">
          <h2 className="text-3xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 bg-clip-text text-transparent mb-2">
            👤 My Profile
          </h2>
          <p className="text-gray-600">Manage your account settings and preferences</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Profile Info Card */}
          <div className="lg:col-span-1">
            <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-6 border border-gray-100">
              <div className="text-center">
                <div className={`w-20 h-20 rounded-full flex items-center justify-center text-white font-bold text-2xl mx-auto mb-4 ${
                  user.role === 'admin' ? 'bg-blue-500' :
                  user.role === 'project_manager' ? 'bg-green-500' :
                  'bg-purple-500'
                }`}>
                  {user.full_name.charAt(0)}
                </div>
                <h3 className="text-xl font-semibold text-gray-900 mb-1">{user.full_name}</h3>
                <p className="text-gray-600 mb-2">{user.email}</p>
                <span className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-semibold ${
                  user.role === 'admin' ? 'bg-blue-100 text-blue-800' :
                  user.role === 'project_manager' ? 'bg-green-100 text-green-800' :
                  'bg-purple-100 text-purple-800'
                } capitalize`}>
                  {user.role.replace('_', ' ')}
                </span>
              </div>

              <div className="mt-6 space-y-4">
                <div className="flex items-center text-sm text-gray-600">
                  <span className="mr-3">📧</span>
                  <span>Email notifications enabled</span>
                </div>
                {user.phone_number && (
                  <div className="flex items-center text-sm text-gray-600">
                    <span className="mr-3">📱</span>
                    <span>WhatsApp notifications enabled</span>
                  </div>
                )}
                <div className="flex items-center text-sm text-gray-600">
                  <span className="mr-3">📅</span>
                  <span>Member since {new Date(user.created_at).toLocaleDateString()}</span>
                </div>
              </div>
            </div>
          </div>

          {/* Profile Form */}
          <div className="lg:col-span-2">
            <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-8 border border-gray-100">
              <h3 className="text-xl font-semibold text-gray-900 mb-6">Account Information</h3>

              <form onSubmit={handleSubmit} className="space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div>
                    <label className="block text-sm font-semibold text-gray-700 mb-2">Username</label>
                    <input
                      type="text"
                      required
                      value={profileData.username}
                      onChange={(e) => setProfileData({...profileData, username: e.target.value})}
                      className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                      placeholder="Enter your username"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-semibold text-gray-700 mb-2">Full Name</label>
                    <input
                      type="text"
                      required
                      value={profileData.full_name}
                      onChange={(e) => setProfileData({...profileData, full_name: e.target.value})}
                      className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                      placeholder="Enter your full name"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-semibold text-gray-700 mb-2">Email Address</label>
                    <input
                      type="email"
                      required
                      value={profileData.email}
                      onChange={(e) => setProfileData({...profileData, email: e.target.value})}
                      className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                      placeholder="Enter your email"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-semibold text-gray-700 mb-2">Phone Number</label>
                    <input
                      type="tel"
                      value={profileData.phone_number}
                      onChange={(e) => setProfileData({...profileData, phone_number: e.target.value})}
                      className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                      placeholder="Enter your phone number"
                    />
                    <p className="text-xs text-gray-500 mt-1">For WhatsApp notifications</p>
                  </div>
                </div>

                <hr className="border-gray-200" />

                <div className="space-y-4">
                  <h4 className="text-lg font-semibold text-gray-900">Change Password</h4>
                  <p className="text-sm text-gray-600">Leave blank to keep your current password</p>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div>
                      <label className="block text-sm font-semibold text-gray-700 mb-2">New Password</label>
                      <input
                        type="password"
                        value={profileData.new_password}
                        onChange={(e) => setProfileData({...profileData, new_password: e.target.value})}
                        className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                        placeholder="Enter new password"
                      />
                    </div>

                    <div>
                      <label className="block text-sm font-semibold text-gray-700 mb-2">Confirm New Password</label>
                      <input
                        type="password"
                        value={profileData.confirm_password}
                        onChange={(e) => setProfileData({...profileData, confirm_password: e.target.value})}
                        className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition duration-200"
                        placeholder="Confirm new password"
                      />
                    </div>
                  </div>
                </div>

                {success && (
                  <div className="bg-green-50 border border-green-200 text-green-700 px-4 py-3 rounded-xl">
                    ✅ {success}
                  </div>
                )}

                {error && (
                  <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl">
                    ❌ {error}
                  </div>
                )}

                <div className="flex justify-end space-x-4 pt-6 border-t border-gray-100">
                  <button
                    type="submit"
                    disabled={loading}
                    className="px-8 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl hover:from-blue-700 hover:to-purple-700 disabled:opacity-50 font-semibold transition duration-200 shadow-lg hover:shadow-xl"
                  >
                    {loading ? 'Updating...' : 'Update Profile'}
                  </button>
                </div>
              </form>
            </div>

            {/* Account Statistics */}
            <div className="mt-8 bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-6 border border-gray-100">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Account Activity</h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="text-center">
                  <div className="text-2xl font-bold text-blue-600">
                    {user.role === 'admin' ? '∞' : user.role === 'project_manager' ? '12' : '8'}
                  </div>
                  <div className="text-sm text-gray-600">
                    {user.role === 'admin' ? 'All Access' : user.role === 'project_manager' ? 'Projects Managed' : 'Tasks Completed'}
                  </div>
                </div>
                <div className="text-center">
                  <div className="text-2xl font-bold text-green-600">95%</div>
                  <div className="text-sm text-gray-600">Performance Score</div>
                </div>
                <div className="text-center">
                  <div className="text-2xl font-bold text-purple-600">24</div>
                  <div className="text-sm text-gray-600">Days Active</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

// Enhanced Dashboard Stats Component
const DashboardStats = ({ stats, userRole, tasks }) => {
  const getStatsCards = () => {
    if (userRole === 'admin') {
      return [
        { 
          title: 'Total Users', 
          value: stats.total_users, 
          icon: '👥',
          color: 'from-blue-500 to-blue-600',
          change: '+12%',
          changeType: 'positive'
        },
        { 
          title: 'Active Projects', 
          value: stats.total_projects, 
          icon: '📋',
          color: 'from-green-500 to-green-600',
          change: '+8%',
          changeType: 'positive'
        },
        { 
          title: 'Total Tasks', 
          value: stats.total_tasks, 
          icon: '✅',
          color: 'from-purple-500 to-purple-600',
          change: '+15%',
          changeType: 'positive'
        },
        { 
          title: 'Completion Rate', 
          value: stats.total_tasks ? Math.round((stats.completed_tasks / stats.total_tasks) * 100) + '%' : '0%', 
          icon: '📈',
          color: 'from-emerald-500 to-emerald-600',
          change: '+5%',
          changeType: 'positive'
        }
      ];
    } else if (userRole === 'project_manager') {
      return [
        { 
          title: 'My Projects', 
          value: stats.managed_projects, 
          icon: '📊',
          color: 'from-blue-500 to-blue-600',
          change: '+3%',
          changeType: 'positive'
        },
        { 
          title: 'Team Tasks', 
          value: stats.total_tasks, 
          icon: '📝',
          color: 'from-purple-500 to-purple-600',
          change: '+10%',
          changeType: 'positive'
        },
        { 
          title: 'Completed', 
          value: stats.completed_tasks, 
          icon: '✅',
          color: 'from-emerald-500 to-emerald-600',
          change: '+7%',
          changeType: 'positive'
        },
        { 
          title: 'Overdue', 
          value: stats.overdue_tasks, 
          icon: '⚠️',
          color: 'from-red-500 to-red-600',
          change: '-2%',
          changeType: 'negative'
        }
      ];
    } else {
      return [
        { 
          title: 'My Tasks', 
          value: stats.assigned_tasks, 
          icon: '📋',
          color: 'from-blue-500 to-blue-600',
          change: '+5%',
          changeType: 'positive'
        },
        { 
          title: 'In Progress', 
          value: stats.pending_tasks, 
          icon: '🔄',
          color: 'from-yellow-500 to-yellow-600',
          change: '+2%',
          changeType: 'positive'
        },
        { 
          title: 'Completed', 
          value: stats.completed_tasks, 
          icon: '✅',
          color: 'from-emerald-500 to-emerald-600',
          change: '+15%',
          changeType: 'positive'
        },
        { 
          title: 'Success Rate', 
          value: stats.assigned_tasks ? Math.round((stats.completed_tasks / stats.assigned_tasks) * 100) + '%' : '0%', 
          icon: '🎯',
          color: 'from-purple-500 to-purple-600',
          change: '+8%',
          changeType: 'positive'
        }
      ];
    }
  };

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
      {getStatsCards().map((stat, index) => (
        <div key={index} className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-6 border border-gray-100 hover:shadow-xl transition-all duration-300">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600 mb-1">{stat.title}</p>
              <p className="text-3xl font-bold text-gray-900">{stat.value || 0}</p>
              <div className="flex items-center mt-2">
                <span className={`text-xs font-semibold ${stat.changeType === 'positive' ? 'text-green-600' : 'text-red-600'}`}>
                  {stat.change}
                </span>
                <span className="text-xs text-gray-500 ml-1">vs last month</span>
              </div>
            </div>
            <div className={`w-12 h-12 bg-gradient-to-r ${stat.color} rounded-xl flex items-center justify-center text-white text-xl shadow-lg`}>
              {stat.icon}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
};

// Enhanced Task List Component
const TaskList = ({ tasks, userRole, onTaskUpdate, onDeleteTask }) => {
  const [reminderModal, setReminderModal] = useState({ isOpen: false, task: null });

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed': return 'bg-green-100 text-green-800 border-green-200';
      case 'in_progress': return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'blocked': return 'bg-red-100 text-red-800 border-red-200';
      default: return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const getPriorityColor = (priority) => {
    switch (priority) {
      case 'urgent': return 'bg-red-100 text-red-800 border-red-200';
      case 'high': return 'bg-orange-100 text-orange-800 border-orange-200';
      case 'medium': return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      default: return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const handleStatusChange = async (taskId, newStatus) => {
    try {
      await axios.put(`${API}/tasks/${taskId}`, { status: newStatus });
      onTaskUpdate();
    } catch (error) {
      console.error('Error updating task status:', error);
    }
  };

  const handleDeleteTask = async (taskId) => {
    if (window.confirm('Are you sure you want to delete this task?')) {
      try {
        await axios.delete(`${API}/tasks/${taskId}`);
        onDeleteTask();
      } catch (error) {
        console.error('Error deleting task:', error);
        alert('Failed to delete task');
      }
    }
  };

  if (!tasks.length) {
    return (
      <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-12 text-center border border-gray-100">
        <div className="text-6xl mb-4">📝</div>
        <p className="text-gray-500 text-lg">No tasks found</p>
        <p className="text-gray-400 text-sm mt-2">Tasks will appear here when they are created</p>
      </div>
    );
  }

  return (
    <>
      <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg overflow-hidden border border-gray-100">
        <div className="px-6 py-4 border-b border-gray-100 bg-gradient-to-r from-gray-50 to-gray-100">
          <h3 className="text-lg font-bold text-gray-900">Recent Tasks</h3>
        </div>
        <div className="divide-y divide-gray-100">
          {tasks.slice(0, 6).map((task) => (
            <div key={task.id} className="p-6 hover:bg-gray-50/50 transition-colors duration-200">
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <h4 className="text-sm font-semibold text-gray-900 mb-2">{task.title}</h4>
                  <p className="text-sm text-gray-600 mb-3 line-clamp-2">{task.description}</p>
                  <div className="flex items-center space-x-3">
                    <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold border ${getStatusColor(task.status)} capitalize`}>
                      {task.status.replace('_', ' ')}
                    </span>
                    <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold border ${getPriorityColor(task.priority)} capitalize`}>
                      {task.priority}
                    </span>
                    {task.due_date && (
                      <span className="text-xs text-gray-500 bg-gray-100 px-2 py-1 rounded-lg">
                        Due: {new Date(task.due_date).toLocaleDateString()}
                      </span>
                    )}
                  </div>
                </div>
                <div className="ml-4 flex items-center space-x-2">
                  {userRole === 'team_member' && task.status !== 'completed' && (
                    <select
                      value={task.status}
                      onChange={(e) => handleStatusChange(task.id, e.target.value)}
                      className="text-sm border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500"
                    >
                      <option value="to_do">To Do</option>
                      <option value="in_progress">In Progress</option>
                      <option value="completed">Completed</option>
                      <option value="blocked">Blocked</option>
                    </select>
                  )}
                  
                  {(userRole === 'admin' || userRole === 'project_manager') && (
                    <div className="flex space-x-2">
                      <button
                        onClick={() => setReminderModal({ isOpen: true, task })}
                        className="text-blue-600 hover:text-blue-800 text-sm font-medium px-3 py-1 rounded-lg hover:bg-blue-50 transition duration-200"
                      >
                        📤 Remind
                      </button>
                      <button
                        onClick={() => handleDeleteTask(task.id)}
                        className="text-red-600 hover:text-red-800 text-sm font-medium px-3 py-1 rounded-lg hover:bg-red-50 transition duration-200"
                      >
                        🗑️ Delete
                      </button>
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      <ReminderModal
        isOpen={reminderModal.isOpen}
        onClose={() => setReminderModal({ isOpen: false, task: null })}
        task={reminderModal.task}
      />
    </>
  );
};

// Enhanced Projects Component
const ProjectsSection = ({ projects, userRole, onProjectUpdate, onProjectDelete, onProjectEdit }) => {
  const handleDeleteProject = async (projectId) => {
    if (window.confirm('Are you sure you want to delete this project? All associated tasks will also be deleted.')) {
      try {
        await axios.delete(`${API}/projects/${projectId}`);
        onProjectDelete();
      } catch (error) {
        console.error('Error deleting project:', error);
        alert('Failed to delete project');
      }
    }
  };

  if (!projects.length) {
    return (
      <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-12 text-center border border-gray-100">
        <div className="text-4xl mb-2">📁</div>
        <p className="text-gray-500">No active projects</p>
      </div>
    );
  }

  return (
    <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg overflow-hidden border border-gray-100">
      <div className="px-6 py-4 border-b border-gray-100 bg-gradient-to-r from-gray-50 to-gray-100">
        <h3 className="text-lg font-bold text-gray-900">📋 Active Projects</h3>
      </div>
      <div className="divide-y divide-gray-100">
        {projects.map((project) => (
          <div key={project.id} className="p-6 hover:bg-gray-50/50 transition-colors duration-200">
            <div className="flex justify-between items-start mb-3">
              <div className="flex-1">
                <div className="flex items-center justify-between mb-2">
                  <h4 className="text-sm font-semibold text-gray-900">{project.name}</h4>
                  <span className="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded-full">Active</span>
                </div>
                <p className="text-sm text-gray-600 mb-3">{project.description}</p>
                <div className="space-y-2">
                  <div className="flex justify-between text-xs text-gray-500">
                    <span>Manager: {project.manager_name}</span>
                    <span>Team: {project.team_member_names?.length || 0} members</span>
                  </div>
                  {project.deadline && (
                    <div className="text-xs text-gray-500">
                      Due: {new Date(project.deadline).toLocaleDateString()}
                    </div>
                  )}
                  <ProgressBar 
                    percentage={project.task_count > 0 ? Math.round((project.completed_tasks / project.task_count) * 100) : 0} 
                    color="blue" 
                    label={`Progress (${project.completed_tasks}/${project.task_count} tasks)`}
                  />
                </div>
              </div>
              <div className="ml-4 flex space-x-2">
                {(userRole === 'admin' || userRole === 'project_manager') && (
                  <button
                    onClick={() => onProjectEdit(project)}
                    className="text-blue-600 hover:text-blue-800 text-sm font-medium px-3 py-1 rounded-lg hover:bg-blue-50 transition duration-200"
                  >
                    ✏️ Edit
                  </button>
                )}
                {(userRole === 'admin' || (userRole === 'project_manager' && project.manager_name === project.manager_name)) && (
                  <button
                    onClick={() => handleDeleteProject(project.id)}
                    className="text-red-600 hover:text-red-800 text-sm font-medium px-3 py-1 rounded-lg hover:bg-red-50 transition duration-200"
                  >
                    🗑️ Delete
                  </button>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// Enhanced User Management Section (Admin Only)
const UserManagementSection = ({ users, onUserEdit, onUserDelete }) => {
  const handleDeleteUser = async (userId) => {
    if (window.confirm('Are you sure you want to delete this user? All associated data will be removed.')) {
      try {
        await axios.delete(`${API}/users/${userId}`);
        onUserDelete();
      } catch (error) {
        console.error('Error deleting user:', error);
        alert('Failed to delete user: ' + (error.response?.data?.detail || 'Unknown error'));
      }
    }
  };

  return (
    <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg overflow-hidden border border-gray-100">
      <div className="px-6 py-4 border-b border-gray-100 bg-gradient-to-r from-gray-50 to-gray-100">
        <h3 className="text-lg font-bold text-gray-900">👥 User Management</h3>
      </div>
      <div className="divide-y divide-gray-100">
        {users.map((userItem) => (
          <div key={userItem.id} className="p-6 flex items-center justify-between hover:bg-gray-50/50 transition-colors duration-200">
            <div className="flex items-center space-x-3">
              <div className={`w-10 h-10 rounded-full flex items-center justify-center text-white font-semibold ${
                userItem.role === 'admin' ? 'bg-blue-500' :
                userItem.role === 'project_manager' ? 'bg-green-500' :
                'bg-purple-500'
              }`}>
                {userItem.full_name.charAt(0)}
              </div>
              <div>
                <h4 className="text-sm font-semibold text-gray-900">{userItem.full_name}</h4>
                <p className="text-xs text-gray-600">{userItem.email}</p>
                <div className="flex items-center space-x-2 mt-1">
                  <p className="text-xs text-gray-500">@{userItem.username}</p>
                  {userItem.phone_number && (
                    <span className="text-xs bg-green-100 text-green-800 px-2 py-1 rounded-full">
                      📱 {userItem.phone_number}
                    </span>
                  )}
                </div>
              </div>
            </div>
            <div className="flex items-center space-x-3">
              <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold ${
                userItem.role === 'admin' ? 'bg-blue-100 text-blue-800' :
                userItem.role === 'project_manager' ? 'bg-green-100 text-green-800' :
                'bg-purple-100 text-purple-800'
              } capitalize`}>
                {userItem.role.replace('_', ' ')}
              </span>
              <div className="flex space-x-2">
                <button
                  onClick={() => onUserEdit(userItem)}
                  className="text-blue-600 hover:text-blue-800 text-sm font-medium px-2 py-1 rounded-lg hover:bg-blue-50 transition duration-200"
                >
                  ✏️
                </button>
                <button
                  onClick={() => handleDeleteUser(userItem.id)}
                  className="text-red-600 hover:text-red-800 text-sm font-medium px-2 py-1 rounded-lg hover:bg-red-50 transition duration-200"
                >
                  🗑️
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// Main Dashboard Component
const Dashboard = ({ user }) => {
  const [stats, setStats] = useState({});
  const [tasks, setTasks] = useState([]);
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(false);
  const [reminderModal, setReminderModal] = useState({ isOpen: false, task: null });

  // Helper functions for task styling
  const getStatusColor = (status) => {
    switch (status) {
      case 'completed': return 'bg-green-100 text-green-800 border-green-200';
      case 'in_progress': return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'blocked': return 'bg-red-100 text-red-800 border-red-200';
      default: return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const getPriorityColor = (priority) => {
    switch (priority) {
      case 'urgent': return 'bg-red-500 text-white';
      case 'high': return 'bg-orange-500 text-white';
      case 'medium': return 'bg-yellow-500 text-white';
      default: return 'bg-gray-500 text-white';
    }
  };
  const [users, setUsers] = useState([]);
  const [teamMembers, setTeamMembers] = useState([]);
  const [projectManagers, setProjectManagers] = useState([]);
  const [weeklyData, setWeeklyData] = useState([]);
  const [monthlyData, setMonthlyData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [createTaskModal, setCreateTaskModal] = useState(false);
  const [projectModal, setProjectModal] = useState({ isOpen: false, project: null });
  const [userModal, setUserModal] = useState({ isOpen: false, user: null });

  const loadData = async () => {
    try {
      setLoading(true);
      
      const statsResponse = await axios.get(`${API}/dashboard/stats`);
      setStats(statsResponse.data);
      
      const tasksResponse = await axios.get(`${API}/tasks`);
      setTasks(tasksResponse.data);
      
      const projectsResponse = await axios.get(`${API}/projects`);
      setProjects(projectsResponse.data);

      // Load analytics
      const weeklyResponse = await axios.get(`${API}/analytics/weekly`);
      setWeeklyData(weeklyResponse.data);

      const monthlyResponse = await axios.get(`${API}/analytics/monthly`);
      setMonthlyData(monthlyResponse.data);
      
      if (user.role === 'admin') {
        const usersResponse = await axios.get(`${API}/users`);
        setUsers(usersResponse.data);

        const managersResponse = await axios.get(`${API}/users/project-managers`);
        setProjectManagers(managersResponse.data);
      }

      if (user.role === 'admin' || user.role === 'project_manager') {
        const teamMembersResponse = await axios.get(`${API}/users/team-members`);
        setTeamMembers(teamMembersResponse.data);
      }
      
    } catch (error) {
      console.error('Error loading data:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [user]);

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <div className="text-lg text-gray-600">Loading your dashboard...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
      <div className="max-w-7xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
        <div className="mb-8 flex justify-between items-center">
          <div>
            <h2 className="text-3xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 bg-clip-text text-transparent mb-2">
              {user.role === 'admin' && '🏢 Admin Dashboard'}
              {user.role === 'project_manager' && '👨‍💼 Manager Dashboard'}
              {user.role === 'team_member' && '👩‍💻 My Workspace'}
            </h2>
            <p className="text-gray-600">
              {user.role === 'admin' && 'Full system control: manage users, projects, and monitor performance'}
              {user.role === 'project_manager' && 'Create and manage projects, assign tasks, track team progress'}
              {user.role === 'team_member' && 'Track your tasks and progress'}
            </p>
          </div>
          
          <div className="flex space-x-3">
            {user.role === 'admin' && (
              <>
                <button
                  onClick={() => setUserModal({ isOpen: true, user: null })}
                  className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 text-white px-6 py-3 rounded-xl font-semibold shadow-lg hover:shadow-xl transition-all duration-200 flex items-center space-x-2"
                >
                  <span>👤</span>
                  <span>Add User</span>
                </button>
                
                <button
                  onClick={() => setProjectModal({ isOpen: true, project: null })}
                  className="bg-gradient-to-r from-green-600 to-emerald-600 hover:from-green-700 hover:to-emerald-700 text-white px-6 py-3 rounded-xl font-semibold shadow-lg hover:shadow-xl transition-all duration-200 flex items-center space-x-2"
                >
                  <span>📁</span>
                  <span>Create Project</span>
                </button>
              </>
            )}

            {user.role === 'project_manager' && (
              <button
                onClick={() => setProjectModal({ isOpen: true, project: null })}
                className="bg-gradient-to-r from-green-600 to-emerald-600 hover:from-green-700 hover:to-emerald-700 text-white px-6 py-3 rounded-xl font-semibold shadow-lg hover:shadow-xl transition-all duration-200 flex items-center space-x-2"
              >
                <span>📁</span>
                <span>Create Project</span>
              </button>
            )}
            
            {(user.role === 'admin' || user.role === 'project_manager') && (
              <button
                onClick={() => setCreateTaskModal(true)}
                className="bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white px-6 py-3 rounded-xl font-semibold shadow-lg hover:shadow-xl transition-all duration-200 flex items-center space-x-2"
              >
                <span>➕</span>
                <span>Create Task</span>
              </button>
            )}
          </div>
        </div>

        <DashboardStats stats={stats} userRole={user.role} tasks={tasks} />

        {/* Urgent Tasks with Countdown Timers */}
        <div className="mb-8">
          <h3 className="text-2xl font-bold text-gray-900 mb-6 flex items-center">
            <span className="mr-3">⏰</span>
            <span>Urgent Tasks</span>
            <span className="ml-3 px-3 py-1 bg-red-100 text-red-700 rounded-full text-sm font-semibold">
              Needs Attention
            </span>
          </h3>
          <div className="bg-white rounded-3xl shadow-xl border border-gray-100 overflow-hidden">
            {tasks.length === 0 ? (
              <div className="p-12 text-center">
                <div className="text-6xl mb-4">✨</div>
                <p className="text-gray-500 text-lg font-medium">All caught up!</p>
                <p className="text-gray-400 text-sm mt-2">No urgent tasks at the moment</p>
              </div>
            ) : (
              <div className="divide-y divide-gray-100">
                {tasks
                  .filter(task => task.due_date && new Date(task.due_date) <= new Date(Date.now() + 2 * 24 * 60 * 60 * 1000))
                  .slice(0, 5)
                  .map((task, index) => (
                    <div key={task.id} className="p-6 hover:bg-gradient-to-r hover:from-blue-50 hover:to-purple-50 transition-all duration-300 group">
                      <div className="flex items-center justify-between">
                        <div className="flex-1 pr-6">
                          <div className="flex items-start space-x-4">
                            {/* Priority Indicator */}
                            <div className={`w-4 h-4 rounded-full mt-1 ${
                              task.priority === 'urgent' ? 'bg-gradient-to-br from-red-500 to-pink-600 shadow-red-200 shadow-lg' :
                              task.priority === 'high' ? 'bg-gradient-to-br from-orange-500 to-red-500 shadow-orange-200 shadow-lg' :
                              task.priority === 'medium' ? 'bg-gradient-to-br from-yellow-500 to-orange-500 shadow-yellow-200 shadow-lg' :
                              'bg-gradient-to-br from-green-500 to-blue-500 shadow-blue-200 shadow-lg'
                            }`}></div>
                            
                            <div className="flex-1">
                              <h4 className="text-lg font-bold text-gray-900 group-hover:text-blue-600 transition-colors duration-200 mb-2">
                                {task.title}
                              </h4>
                              <p className="text-gray-600 text-sm leading-relaxed mb-3 line-clamp-2">
                                {task.description}
                              </p>
                              
                              {/* Task Meta Info */}
                              <div className="flex items-center space-x-4 text-xs text-gray-500">
                                <span className={`inline-flex items-center px-3 py-1 rounded-full font-semibold border-2 ${getStatusColor(task.status)} capitalize`}>
                                  {task.status === 'completed' && '✅ '}
                                  {task.status === 'in_progress' && '🔄 '}
                                  {task.status === 'blocked' && '🚫 '}
                                  {task.status === 'to_do' && '📝 '}
                                  {task.status.replace('_', ' ')}
                                </span>
                                <span className="flex items-center">
                                  <span className="mr-1">📅</span>
                                  Due {new Date(task.due_date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
                                </span>
                              </div>
                            </div>
                          </div>
                        </div>
                        
                        {/* Timer and Actions */}
                        <div className="flex flex-col items-end space-y-3">
                          {/* Countdown Timer */}
                          <CountdownTimer 
                            dueDate={task.due_date}
                            className="px-4 py-2 text-sm font-bold shadow-lg"
                            prefix=""
                          />
                          
                          {/* Quick Actions */}
                          {(user.role === 'admin' || user.role === 'project_manager') && (
                            <button
                              onClick={() => setReminderModal({ isOpen: true, task })}
                              className="px-4 py-2 bg-gradient-to-r from-blue-500 to-blue-600 text-white text-sm font-semibold rounded-xl hover:from-blue-600 hover:to-blue-700 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:scale-105 flex items-center space-x-2"
                            >
                              <span>📤</span>
                              <span>Send Reminder</span>
                            </button>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
              </div>
            )}
          </div>
        </div>

        {/* Performance Analytics Row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-6 border border-gray-100">
            <h3 className="text-lg font-bold text-gray-900 mb-4">📊 Weekly Performance</h3>
            <div className="h-64">
              <WeeklyPerformanceChart weeklyData={weeklyData} />
            </div>
          </div>

          <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-6 border border-gray-100">
            <h3 className="text-lg font-bold text-gray-900 mb-4">📈 Monthly Productivity</h3>
            <div className="h-64">
              <MonthlyPerformanceChart monthlyData={monthlyData} />
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 mb-8">
          <div className="lg:col-span-2">
            <TaskList 
              tasks={tasks} 
              userRole={user.role} 
              onTaskUpdate={loadData}
              onDeleteTask={loadData}
            />
          </div>
          
          <div className="space-y-6">
            <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-6 border border-gray-100">
              <h3 className="text-lg font-bold text-gray-900 mb-4">📊 Task Status Overview</h3>
              <div className="h-64">
                <TaskStatusChart tasks={tasks} />
              </div>
            </div>

            <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-6 border border-gray-100">
              <h3 className="text-lg font-bold text-gray-900 mb-4">🎯 Priority Distribution</h3>
              <div className="h-64">
                <PriorityChart tasks={tasks} />
              </div>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          <ProjectsSection 
            projects={projects}
            userRole={user.role}
            onProjectUpdate={loadData}
            onProjectDelete={loadData}
            onProjectEdit={(project) => setProjectModal({ isOpen: true, project })}
          />

          {user.role === 'admin' && users.length > 0 ? (
            <UserManagementSection 
              users={users}
              onUserEdit={(user) => setUserModal({ isOpen: true, user })}
              onUserDelete={loadData}
            />
          ) : user.role !== 'admin' && (
            <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-6 border border-gray-100">
              <h3 className="text-lg font-bold text-gray-900 mb-4">📈 Performance Metrics</h3>
              <div className="space-y-4">
                <div>
                  <ProgressBar 
                    percentage={stats.assigned_tasks ? Math.round((stats.completed_tasks / stats.assigned_tasks) * 100) : 0} 
                    color="green" 
                    label="Task Completion Rate"
                  />
                </div>
                <div>
                  <ProgressBar 
                    percentage={85} 
                    color="blue" 
                    label="On-Time Delivery"
                  />
                </div>
                <div>
                  <ProgressBar 
                    percentage={92} 
                    color="purple" 
                    label="Quality Score"
                  />
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      <TaskCreateModal
        isOpen={createTaskModal}
        onClose={() => setCreateTaskModal(false)}
        onTaskCreated={loadData}
        projects={projects}
        teamMembers={teamMembers}
      />

      <ProjectModal
        isOpen={projectModal.isOpen}
        onClose={() => setProjectModal({ isOpen: false, project: null })}
        onProjectSaved={loadData}
        project={projectModal.project}
        projectManagers={projectManagers}
        teamMembers={teamMembers}
      />

      <UserModal
        isOpen={userModal.isOpen}
        onClose={() => setUserModal({ isOpen: false, user: null })}
        onUserSaved={loadData}
        user={userModal.user}
      />
      
      {/* Reminder Modal */}
      {reminderModal.isOpen && (
        <ReminderModal
          isOpen={reminderModal.isOpen}
          onClose={() => setReminderModal({ isOpen: false, task: null })}
          task={reminderModal.task}
        />
      )}
    </div>
  );
};

// Placeholder View Components
const UsersView = ({ user }) => {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [userModal, setUserModal] = useState({ isOpen: false, user: null });

  const loadUsers = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API}/users`);
      setUsers(response.data);
    } catch (error) {
      console.error('Error loading users:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadUsers();
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 flex items-center justify-center">
        <div className="text-lg text-gray-600">Loading users...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
      <div className="max-w-7xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
        <div className="mb-8 flex justify-between items-center">
          <div>
            <h2 className="text-3xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 bg-clip-text text-transparent mb-2">
              👥 User Management
            </h2>
            <p className="text-gray-600">Manage all system users and their roles</p>
          </div>
          <button
            onClick={() => setUserModal({ isOpen: true, user: null })}
            className="bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white px-6 py-3 rounded-xl font-semibold shadow-lg hover:shadow-xl transition-all duration-200 flex items-center space-x-2"
          >
            <span>➕</span>
            <span>Add User</span>
          </button>
        </div>

        <UserManagementSection 
          users={users}
          onUserEdit={(user) => setUserModal({ isOpen: true, user })}
          onUserDelete={loadUsers}
        />

        <UserModal
          isOpen={userModal.isOpen}
          onClose={() => setUserModal({ isOpen: false, user: null })}
          onUserSaved={loadUsers}
          user={userModal.user}
        />
      </div>
    </div>
  );
};

const ProjectsView = ({ user }) => {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [createModal, setCreateModal] = useState(false);
  const [editModal, setEditModal] = useState({ isOpen: false, project: null });
  const [teamMembers, setTeamMembers] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterStatus, setFilterStatus] = useState('all');

  useEffect(() => {
    fetchProjects();
    if (user.role === 'admin' || user.role === 'project_manager') {
      fetchTeamMembers();
    }
  }, []);

  const fetchProjects = async () => {
    setLoading(true);
    try {
      const response = await axios.get(`${API}/projects`);
      setProjects(response.data);
    } catch (error) {
      setError('Failed to fetch projects');
      console.error('Error fetching projects:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchTeamMembers = async () => {
    try {
      const response = await axios.get(`${API}/users/team-members`);
      setTeamMembers(response.data);
    } catch (error) {
      console.error('Error fetching team members:', error);
    }
  };

  const handleDeleteProject = async (projectId, projectName) => {
    if (window.confirm(`Are you sure you want to delete the project "${projectName}"? This action cannot be undone.`)) {
      try {
        await axios.delete(`${API}/projects/${projectId}`);
        fetchProjects(); // Refresh the list
      } catch (error) {
        console.error('Error deleting project:', error);
        alert('Failed to delete project. Please try again.');
      }
    }
  };

  const getProjectStatus = (project) => {
    const total = project.task_count || 0;
    const completed = project.completed_tasks || 0;
    
    if (total === 0) return { status: 'Not Started', color: 'bg-gray-100 text-gray-800' };
    if (completed === total) return { status: 'Completed', color: 'bg-green-100 text-green-800' };
    if (completed > 0) return { status: 'In Progress', color: 'bg-blue-100 text-blue-800' };
    return { status: 'Not Started', color: 'bg-yellow-100 text-yellow-800' };
  };

  const getPageTitle = () => {
    switch (user.role) {
      case 'admin': return 'All Projects';
      case 'project_manager': return 'My Projects';
      default: return 'My Projects';
    }
  };

  const getPageDescription = () => {
    switch (user.role) {
      case 'admin': return 'Manage all projects across the organization';
      case 'project_manager': return 'Manage your assigned projects and teams';
      default: return 'View projects you\'re part of';
    }
  };

  const filteredProjects = projects.filter(project => {
    const matchesSearch = project.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         project.description.toLowerCase().includes(searchTerm.toLowerCase());
    
    if (filterStatus === 'all') return matchesSearch;
    
    const projectStatus = getProjectStatus(project).status.toLowerCase();
    return matchesSearch && projectStatus.includes(filterStatus.toLowerCase());
  });

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading projects...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
      <div className="max-w-7xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <div className="flex justify-between items-start">
            <div>
              <h2 className="text-3xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 bg-clip-text text-transparent mb-2">
                📁 {getPageTitle()}
              </h2>
              <p className="text-gray-600">{getPageDescription()}</p>
            </div>
            {(user.role === 'admin' || user.role === 'project_manager') && (
              <button
                onClick={() => setCreateModal(true)}
                className="px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl hover:from-blue-700 hover:to-purple-700 font-semibold transition duration-200 shadow-lg hover:shadow-xl flex items-center space-x-2"
              >
                <span>➕</span>
                <span>Create Project</span>
              </button>
            )}
          </div>
        </div>

        {error && (
          <div className="mb-6 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl">
            ❌ {error}
          </div>
        )}

        {/* Filters */}
        <div className="mb-6 flex flex-col sm:flex-row gap-4">
          <div className="flex-1">
            <input
              type="text"
              placeholder="Search projects..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
          </div>
          <div className="sm:w-48">
            <select
              value={filterStatus}
              onChange={(e) => setFilterStatus(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            >
              <option value="all">All Status</option>
              <option value="not started">Not Started</option>
              <option value="progress">In Progress</option>
              <option value="completed">Completed</option>
            </select>
          </div>
        </div>

        {/* Projects Grid */}
        {filteredProjects.length === 0 ? (
          <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-12 text-center border border-gray-100">
            <div className="text-6xl mb-4">📁</div>
            <p className="text-gray-500 text-lg">
              {projects.length === 0 ? 'No projects found' : 'No projects match your search'}
            </p>
            <p className="text-gray-400 text-sm mt-2">
              {user.role === 'team_member' 
                ? 'Projects you\'re part of will appear here'
                : 'Create your first project to get started'
              }
            </p>
            {(user.role === 'admin' || user.role === 'project_manager') && projects.length === 0 && (
              <button
                onClick={() => setCreateModal(true)}
                className="mt-4 px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl hover:from-blue-700 hover:to-purple-700 font-semibold transition duration-200"
              >
                Create Your First Project
              </button>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredProjects.map((project) => {
              const projectStatus = getProjectStatus(project);
              const progress = project.task_count > 0 ? (project.completed_tasks / project.task_count) * 100 : 0;
              
              return (
                <div key={project.id} className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg border border-gray-100 hover:shadow-xl transition-all duration-300 overflow-hidden">
                  {/* Project Header */}
                  <div className="p-6 pb-4">
                    <div className="flex justify-between items-start mb-3">
                      <h3 className="text-xl font-semibold text-gray-900 line-clamp-1">{project.name}</h3>
                      <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-semibold ${projectStatus.color}`}>
                        {projectStatus.status}
                      </span>
                    </div>
                    <p className="text-gray-600 text-sm line-clamp-2 mb-4">{project.description}</p>
                    
                    {/* Project Deadline Countdown */}
                    {project.deadline && (
                      <div className="mb-3">
                        <CountdownTimer 
                          dueDate={project.deadline}
                          prefix="Project due in: "
                          className="w-full justify-center"
                        />
                      </div>
                    )}
                  </div>

                  {/* Progress Section */}
                  <div className="px-6 pb-4">
                    <div className="flex justify-between text-sm text-gray-600 mb-2">
                      <span>Progress</span>
                      <span>{Math.round(progress)}%</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-3">
                      <div 
                        className="bg-gradient-to-r from-blue-500 to-green-500 h-3 rounded-full transition-all duration-300"
                        style={{ width: `${progress}%` }}
                      ></div>
                    </div>
                  </div>

                  {/* Project Stats */}
                  <div className="px-6 pb-4">
                    <div className="grid grid-cols-3 gap-4 text-center">
                      <div>
                        <div className="text-lg font-bold text-blue-600">{project.task_count || 0}</div>
                        <div className="text-xs text-gray-500">Total Tasks</div>
                      </div>
                      <div>
                        <div className="text-lg font-bold text-green-600">{project.completed_tasks || 0}</div>
                        <div className="text-xs text-gray-500">Completed</div>
                      </div>
                      <div>
                        <div className="text-lg font-bold text-purple-600">{project.team_member_names?.length || 0}</div>
                        <div className="text-xs text-gray-500">Team Members</div>
                      </div>
                    </div>
                  </div>

                  {/* Project Details */}
                  <div className="px-6 pb-4 space-y-2">
                    <div className="flex items-center text-sm text-gray-600">
                      <span className="mr-2">👤</span>
                      <span className="font-medium">Manager:</span>
                      <span className="ml-1">{project.manager_name}</span>
                    </div>
                    {project.deadline && (
                      <div className="flex items-center text-sm text-gray-600">
                        <span className="mr-2">📅</span>
                        <span className="font-medium">Deadline:</span>
                        <span className="ml-1">{new Date(project.deadline).toLocaleDateString()}</span>
                      </div>
                    )}
                    {project.team_member_names && project.team_member_names.length > 0 && (
                      <div className="flex items-start text-sm text-gray-600">
                        <span className="mr-2">👥</span>
                        <div>
                          <span className="font-medium">Team:</span>
                          <div className="ml-1 mt-1">
                            {project.team_member_names.slice(0, 3).map((member, index) => (
                              <span
                                key={index}
                                className="inline-block bg-gray-100 text-gray-700 px-2 py-1 rounded text-xs mr-1 mb-1"
                              >
                                {member}
                              </span>
                            ))}
                            {project.team_member_names.length > 3 && (
                              <span className="inline-block bg-gray-100 text-gray-700 px-2 py-1 rounded text-xs">
                                +{project.team_member_names.length - 3} more
                              </span>
                            )}
                          </div>
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Action Buttons */}
                  {(user.role === 'admin' || (user.role === 'project_manager' && project.manager_id === user.id)) && (
                    <div className="px-6 py-4 bg-gray-50 flex justify-end space-x-2">
                      <button
                        onClick={() => setEditModal({ isOpen: true, project })}
                        className="px-3 py-2 text-blue-600 hover:text-blue-800 text-sm font-medium rounded-lg hover:bg-blue-50 transition duration-200"
                      >
                        ✏️ Edit
                      </button>
                      <button
                        onClick={() => handleDeleteProject(project.id, project.name)}
                        className="px-3 py-2 text-red-600 hover:text-red-800 text-sm font-medium rounded-lg hover:bg-red-50 transition duration-200"
                      >
                        🗑️ Delete
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}

        {/* Project Creation Modal */}
        {createModal && (
          <ProjectCreateModal
            isOpen={createModal}
            onClose={() => setCreateModal(false)}
            onProjectCreated={() => {
              fetchProjects();
              setCreateModal(false);
            }}
            teamMembers={teamMembers}
            user={user}
          />
        )}

        {/* Project Edit Modal */}
        {editModal.isOpen && (
          <ProjectEditModal
            isOpen={editModal.isOpen}
            project={editModal.project}
            onClose={() => setEditModal({ isOpen: false, project: null })}
            onProjectUpdated={() => {
              fetchProjects();
              setEditModal({ isOpen: false, project: null });
            }}
            teamMembers={teamMembers}
            user={user}
          />
        )}
      </div>
    </div>
  );
};

const TasksView = ({ user }) => {
  const [tasks, setTasks] = useState([]);
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState('tasks');
  const [taskCreateModal, setTaskCreateModal] = useState(false);
  const [reminderModal, setReminderModal] = useState({ isOpen: false, task: null });
  const [teamMembers, setTeamMembers] = useState([]);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      // Fetch tasks
      const tasksResponse = await axios.get(`${API}/tasks`);
      setTasks(tasksResponse.data);

      // Fetch projects
      const projectsResponse = await axios.get(`${API}/projects`);
      setProjects(projectsResponse.data);

      // Fetch team members if user can create tasks
      if (user.role === 'admin' || user.role === 'project_manager') {
        const teamResponse = await axios.get(`${API}/users/team-members`);
        setTeamMembers(teamResponse.data);
      }
    } catch (error) {
      setError('Failed to fetch data');
      console.error('Error fetching data:', error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed': return 'bg-green-100 text-green-800 border-green-200';
      case 'in_progress': return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'blocked': return 'bg-red-100 text-red-800 border-red-200';
      default: return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const getPriorityColor = (priority) => {
    switch (priority) {
      case 'urgent': return 'bg-red-500 text-white';
      case 'high': return 'bg-orange-500 text-white';
      case 'medium': return 'bg-yellow-500 text-white';
      default: return 'bg-gray-500 text-white';
    }
  };

  const handleStatusChange = async (taskId, newStatus) => {
    try {
      await axios.put(`${API}/tasks/${taskId}`, { status: newStatus });
      fetchData(); // Refresh data
    } catch (error) {
      console.error('Error updating task status:', error);
      alert('Failed to update task status');
    }
  };

  const handleDeleteTask = async (taskId) => {
    if (window.confirm('Are you sure you want to delete this task?')) {
      try {
        await axios.delete(`${API}/tasks/${taskId}`);
        fetchData(); // Refresh data
      } catch (error) {
        console.error('Error deleting task:', error);
        alert('Failed to delete task');
      }
    }
  };

  const getPageTitle = () => {
    switch (user.role) {
      case 'admin': return 'All Tasks & Projects';
      case 'project_manager': return 'My Team Tasks & Projects';
      default: return 'My Tasks';
    }
  };

  const getPageDescription = () => {
    switch (user.role) {
      case 'admin': return 'Manage all tasks and projects across the organization';
      case 'project_manager': return 'Manage tasks and projects for your team';
      default: return 'View and update your assigned tasks';
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading tasks and projects...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
      <div className="max-w-7xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <div className="flex justify-between items-start">
            <div>
              <h2 className="text-3xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 bg-clip-text text-transparent mb-2">
                ✅ {getPageTitle()}
              </h2>
              <p className="text-gray-600">{getPageDescription()}</p>
            </div>
            {(user.role === 'admin' || user.role === 'project_manager') && (
              <button
                onClick={() => setTaskCreateModal(true)}
                className="px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl hover:from-blue-700 hover:to-purple-700 font-semibold transition duration-200 shadow-lg hover:shadow-xl flex items-center space-x-2"
              >
                <span>➕</span>
                <span>Create Task</span>
              </button>
            )}
          </div>
        </div>

        {error && (
          <div className="mb-6 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl">
            ❌ {error}
          </div>
        )}

        {/* Tabs */}
        <div className="mb-8">
          <div className="border-b border-gray-200">
            <nav className="-mb-px flex space-x-8">
              <button
                onClick={() => setActiveTab('tasks')}
                className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors duration-200 ${
                  activeTab === 'tasks'
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                📝 Tasks ({tasks.length})
              </button>
              <button
                onClick={() => setActiveTab('projects')}
                className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors duration-200 ${
                  activeTab === 'projects'
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                📁 Projects ({projects.length})
              </button>
            </nav>
          </div>
        </div>

        {/* Tasks Tab */}
        {activeTab === 'tasks' && (
          <div className="space-y-6">
            {tasks.length === 0 ? (
              <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-12 text-center border border-gray-100">
                <div className="text-6xl mb-4">📝</div>
                <p className="text-gray-500 text-lg">No tasks found</p>
                <p className="text-gray-400 text-sm mt-2">
                  {user.role === 'team_member' 
                    ? 'Tasks assigned to you will appear here'
                    : 'Create your first task to get started'
                  }
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {tasks.map((task) => (
                  <div key={task.id} className="group bg-white rounded-3xl shadow-lg hover:shadow-2xl transition-all duration-300 overflow-hidden border border-gray-100 hover:border-blue-200 transform hover:-translate-y-1">
                    {/* Task Header with Priority Indicator */}
                    <div className="relative p-6 pb-4">
                      {/* Priority Stripe */}
                      <div className={`absolute top-0 left-0 right-0 h-1 ${
                        task.priority === 'urgent' ? 'bg-gradient-to-r from-red-500 to-pink-500' :
                        task.priority === 'high' ? 'bg-gradient-to-r from-orange-500 to-red-500' :
                        task.priority === 'medium' ? 'bg-gradient-to-r from-yellow-500 to-orange-500' :
                        'bg-gradient-to-r from-green-500 to-blue-500'
                      }`}></div>
                      
                      {/* Task Title and Status */}
                      <div className="flex justify-between items-start mb-3">
                        <h3 className="text-lg font-bold text-gray-900 line-clamp-2 group-hover:text-blue-600 transition-colors duration-200">
                          {task.title}
                        </h3>
                        <div className="ml-3 flex-shrink-0">
                          <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold border-2 ${getStatusColor(task.status)} capitalize shadow-sm`}>
                            {task.status === 'completed' && '✅ '}
                            {task.status === 'in_progress' && '🔄 '}
                            {task.status === 'blocked' && '🚫 '}
                            {task.status === 'to_do' && '📝 '}
                            {task.status.replace('_', ' ')}
                          </span>
                        </div>
                      </div>
                      
                      {/* Task Description */}
                      <p className="text-gray-600 text-sm line-clamp-2 mb-4 leading-relaxed">
                        {task.description}
                      </p>
                      
                      {/* Due Date Countdown Timer - Prominent Display */}
                      {task.due_date && (
                        <div className="mb-4">
                          <CountdownTimer 
                            dueDate={task.due_date} 
                            className="w-full justify-center py-2 px-4 text-sm font-bold shadow-sm"
                            prefix=""
                          />
                        </div>
                      )}
                    </div>

                    {/* Task Metadata */}
                    <div className="px-6 pb-4">
                      <div className="space-y-3">
                        {/* Due Date Display */}
                        {task.due_date && (
                          <div className="flex items-center text-sm text-gray-500">
                            <span className="mr-2">📅</span>
                            <span className="font-medium">Due:</span>
                            <span className="ml-1">{new Date(task.due_date).toLocaleDateString('en-US', {
                              month: 'short',
                              day: 'numeric',
                              year: 'numeric'
                            })}</span>
                          </div>
                        )}
                        
                        {/* Assignment Info */}
                        <div className="flex items-center text-sm text-gray-500">
                          <span className="mr-2">👤</span>
                          <span className="font-medium">
                            {user.role === 'team_member' && task.assigned_to === user.id 
                              ? 'Assigned to me'
                              : 'Assigned task'
                            }
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* Action Bar */}
                    <div className="px-6 py-4 bg-gray-50 border-t border-gray-100">
                      <div className="flex justify-between items-center">
                        {/* Team Member Actions */}
                        {user.role === 'team_member' && task.assigned_to === user.id && task.status !== 'completed' && (
                          <select
                            value={task.status}
                            onChange={(e) => handleStatusChange(task.id, e.target.value)}
                            className="flex-1 text-sm border-2 border-gray-200 rounded-xl px-4 py-2 focus:ring-4 focus:ring-blue-100 focus:border-blue-500 bg-white font-medium transition-all duration-200 hover:border-blue-300"
                          >
                            <option value="to_do">📝 To Do</option>
                            <option value="in_progress">🔄 In Progress</option>
                            <option value="completed">✅ Completed</option>
                            <option value="blocked">🚫 Blocked</option>
                          </select>
                        )}
                        
                        {/* Manager/Admin Actions */}
                        {(user.role === 'admin' || user.role === 'project_manager') && (
                          <div className="flex space-x-2 w-full">
                            <button
                              onClick={() => setReminderModal({ isOpen: true, task })}
                              className="flex-1 px-4 py-2 bg-gradient-to-r from-blue-500 to-blue-600 text-white text-sm font-semibold rounded-xl hover:from-blue-600 hover:to-blue-700 transition-all duration-200 shadow-md hover:shadow-lg transform hover:scale-105 flex items-center justify-center space-x-2"
                            >
                              <span>📤</span>
                              <span>Remind</span>
                            </button>
                            <button
                              onClick={() => handleDeleteTask(task.id)}
                              className="px-4 py-2 bg-gradient-to-r from-red-500 to-red-600 text-white text-sm font-semibold rounded-xl hover:from-red-600 hover:to-red-700 transition-all duration-200 shadow-md hover:shadow-lg transform hover:scale-105 flex items-center justify-center"
                            >
                              <span>🗑️</span>
                            </button>
                          </div>
                        )}
                        
                        {/* Completed Task Display */}
                        {task.status === 'completed' && (
                          <div className="flex-1 text-center">
                            <span className="inline-flex items-center px-4 py-2 bg-gradient-to-r from-green-100 to-green-200 text-green-800 text-sm font-semibold rounded-xl border-2 border-green-300">
                              <span className="mr-2">🎉</span>
                              <span>Task Completed!</span>
                            </span>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Projects Tab */}
        {activeTab === 'projects' && (
          <div className="space-y-6">
            {projects.length === 0 ? (
              <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-12 text-center border border-gray-100">
                <div className="text-6xl mb-4">📁</div>
                <p className="text-gray-500 text-lg">No projects found</p>
                <p className="text-gray-400 text-sm mt-2">
                  {user.role === 'team_member' 
                    ? 'Projects you\'re part of will appear here'
                    : 'Create your first project to get started'
                  }
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {projects.map((project) => (
                  <div key={project.id} className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-6 border border-gray-100 hover:shadow-xl transition-all duration-300">
                    {/* Project Header */}
                    <div className="mb-4">
                      <h3 className="text-lg font-semibold text-gray-900 mb-2">{project.name}</h3>
                      <p className="text-sm text-gray-600 line-clamp-2">{project.description}</p>
                    </div>

                    {/* Project Stats */}
                    <div className="grid grid-cols-2 gap-4 mb-4">
                      <div className="text-center">
                        <div className="text-2xl font-bold text-blue-600">{project.task_count || 0}</div>
                        <div className="text-xs text-gray-500">Total Tasks</div>
                      </div>
                      <div className="text-center">
                        <div className="text-2xl font-bold text-green-600">{project.completed_tasks || 0}</div>
                        <div className="text-xs text-gray-500">Completed</div>
                      </div>
                    </div>

                    {/* Progress Bar */}
                    <div className="mb-4">
                      <div className="flex justify-between text-sm text-gray-600 mb-1">
                        <span>Progress</span>
                        <span>
                          {project.task_count > 0 
                            ? Math.round((project.completed_tasks / project.task_count) * 100)
                            : 0
                          }%
                        </span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div 
                          className="bg-gradient-to-r from-blue-500 to-green-500 h-2 rounded-full transition-all duration-300"
                          style={{ 
                            width: `${project.task_count > 0 
                              ? (project.completed_tasks / project.task_count) * 100 
                              : 0
                            }%` 
                          }}
                        ></div>
                      </div>
                    </div>

                    {/* Project Details */}
                    <div className="space-y-2 mb-4">
                      <div className="flex items-center text-sm text-gray-600">
                        <span className="mr-2">👤</span>
                        <span>Manager: {project.manager_name}</span>
                      </div>
                      {project.deadline && (
                        <div className="flex items-center text-sm text-gray-600">
                          <span className="mr-2">📅</span>
                          <span>Due: {new Date(project.deadline).toLocaleDateString()}</span>
                        </div>
                      )}
                      <div className="flex items-center text-sm text-gray-600">
                        <span className="mr-2">👥</span>
                        <span>Team: {project.team_member_names?.length || 0} members</span>
                      </div>
                    </div>

                    {/* Project Status */}
                    <div className="flex justify-between items-center">
                      <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold ${
                        project.task_count === 0 ? 'bg-gray-100 text-gray-800' :
                        project.completed_tasks === project.task_count ? 'bg-green-100 text-green-800' :
                        project.completed_tasks > 0 ? 'bg-blue-100 text-blue-800' :
                        'bg-yellow-100 text-yellow-800'
                      }`}>
                        {project.task_count === 0 ? 'No Tasks' :
                         project.completed_tasks === project.task_count ? 'Completed' :
                         project.completed_tasks > 0 ? 'In Progress' :
                         'Not Started'
                        }
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Task Creation Modal */}
        {taskCreateModal && (
          <TaskCreateModal
            isOpen={taskCreateModal}
            onClose={() => setTaskCreateModal(false)}
            onTaskCreated={() => {
              fetchData();
              setTaskCreateModal(false);
            }}
            projects={projects}
            teamMembers={teamMembers}
          />
        )}

        {/* Reminder Modal */}
        {reminderModal.isOpen && (
          <ReminderModal
            isOpen={reminderModal.isOpen}
            onClose={() => setReminderModal({ isOpen: false, task: null })}
            task={reminderModal.task}
          />
        )}
      </div>
    </div>
  );
};

const AnalyticsView = ({ user }) => {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
      <div className="max-w-7xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
        <div className="mb-8">
          <h2 className="text-3xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 bg-clip-text text-transparent mb-2">
            📊 Analytics
          </h2>
          <p className="text-gray-600">View detailed performance analytics</p>
        </div>
        <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg p-12 text-center border border-gray-100">
          <div className="text-6xl mb-4">📈</div>
          <p className="text-gray-500 text-lg">Advanced analytics coming soon!</p>
          <p className="text-gray-400 text-sm mt-2">Comprehensive reporting and insights will be available here</p>
        </div>
      </div>
    </div>
  );
};

const SettingsView = ({ user }) => {
  const [emailSettings, setEmailSettings] = useState({
    current_provider: 'openai',
    mailchimp_configured: false,
    brevo_configured: false,
    openai_configured: false,
    mailchimp_connection_status: null,
    brevo_connection_status: null
  });
  const [formData, setFormData] = useState({
    provider: 'openai',
    openai_api_key: '',
    mailchimp_api_key: '',
    mailchimp_from_email: '',
    mailchimp_from_name: 'TaskFlow Pro',
    brevo_api_key: '',
    brevo_from_email: '',
    brevo_from_name: 'TaskFlow Pro'
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [message, setMessage] = useState({ type: '', text: '' });

  useEffect(() => {
    fetchEmailSettings();
  }, []);

  const fetchEmailSettings = async () => {
    try {
      const response = await axios.get(`${API}/settings/email-service`);
      setEmailSettings(response.data);
      setFormData({
        provider: response.data.current_provider,
        openai_api_key: '',
        mailchimp_api_key: '',
        mailchimp_from_email: '',
        mailchimp_from_name: 'TaskFlow Pro',
        brevo_api_key: '',
        brevo_from_email: '',
        brevo_from_name: 'TaskFlow Pro'
      });
    } catch (error) {
      setMessage({ type: 'error', text: 'Failed to load email settings' });
    } finally {
      setLoading(false);
    }
  };

  const handleSaveSettings = async () => {
    setSaving(true);
    setMessage({ type: '', text: '' });

    try {
      const response = await axios.post(`${API}/settings/email-service`, formData);
      setEmailSettings(response.data);
      setMessage({ type: 'success', text: 'Email settings updated successfully!' });
      
      // Clear sensitive fields
      setFormData(prev => ({
        ...prev,
        openai_api_key: '',
        mailchimp_api_key: '',
        brevo_api_key: ''
      }));
    } catch (error) {
      setMessage({ type: 'error', text: error.response?.data?.detail || 'Failed to update settings' });
    } finally {
      setSaving(false);
    }
  };

  const handleTestEmail = async () => {
    setTesting(true);
    setMessage({ type: '', text: '' });

    try {
      const response = await axios.post(`${API}/settings/email-service/test`);
      setMessage({ 
        type: response.data.success ? 'success' : 'error', 
        text: response.data.message 
      });
    } catch (error) {
      setMessage({ type: 'error', text: error.response?.data?.detail || 'Email test failed' });
    } finally {
      setTesting(false);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'connected': return 'text-green-600 bg-green-100';
      case 'disconnected': return 'text-red-600 bg-red-100';
      case 'not_configured': return 'text-gray-600 bg-gray-100';
      default: return 'text-yellow-600 bg-yellow-100';
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'connected': return '✅';
      case 'disconnected': return '❌';
      case 'not_configured': return '⚠️';
      default: return '⏳';
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading settings...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
      <div className="max-w-4xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <h2 className="text-3xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 bg-clip-text text-transparent mb-2">
            ⚙️ Settings
          </h2>
          <p className="text-gray-600">Configure your application preferences</p>
        </div>

        {/* Message */}
        {message.text && (
          <div className={`mb-6 p-4 rounded-xl ${
            message.type === 'success' ? 'bg-green-50 border border-green-200 text-green-700' :
            'bg-red-50 border border-red-200 text-red-700'
          }`}>
            {message.type === 'success' ? '✅' : '❌'} {message.text}
          </div>
        )}

        {/* Email Service Settings */}
        <div className="bg-white/80 backdrop-blur-sm rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
          <div className="px-6 py-4 bg-gradient-to-r from-blue-600 to-purple-600 text-white">
            <h3 className="text-xl font-semibold flex items-center">
              📧 Email Service Configuration
            </h3>
            <p className="text-blue-100 text-sm mt-1">Manage email notification services</p>
          </div>

          <div className="p-6">
            {/* Current Status */}
            <div className="mb-8">
              <h4 className="text-lg font-semibold mb-4 text-gray-900">Current Configuration</h4>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="bg-gray-50 p-4 rounded-lg">
                  <div className="text-sm text-gray-600 mb-1">Active Provider</div>
                  <div className="font-semibold text-gray-900 capitalize">
                    {emailSettings.current_provider}
                  </div>
                </div>
                <div className="bg-gray-50 p-4 rounded-lg">
                  <div className="text-sm text-gray-600 mb-1">OpenAI Status</div>
                  <div className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-semibold ${
                    emailSettings.openai_configured ? 'text-green-600 bg-green-100' : 'text-gray-600 bg-gray-100'
                  }`}>
                    {emailSettings.openai_configured ? '✅ Configured' : '⚠️ Not Configured'}
                  </div>
                </div>
                <div className="bg-gray-50 p-4 rounded-lg">
                  <div className="text-sm text-gray-600 mb-1">Mailchimp Status</div>
                  <div className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-semibold ${
                    getStatusColor(emailSettings.mailchimp_connection_status)
                  }`}>
                    {getStatusIcon(emailSettings.mailchimp_connection_status)} {
                      emailSettings.mailchimp_connection_status === 'connected' ? 'Connected' :
                      emailSettings.mailchimp_connection_status === 'disconnected' ? 'Disconnected' :
                      emailSettings.mailchimp_connection_status === 'not_configured' ? 'Not Configured' :
                      'Error'
                    }
                  </div>
                </div>
                <div className="bg-gray-50 p-4 rounded-lg">
                  <div className="text-sm text-gray-600 mb-1">Brevo Status</div>
                  <div className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-semibold ${
                    getStatusColor(emailSettings.brevo_connection_status)
                  }`}>
                    {getStatusIcon(emailSettings.brevo_connection_status)} {
                      emailSettings.brevo_connection_status === 'connected' ? 'Connected' :
                      emailSettings.brevo_connection_status === 'disconnected' ? 'Disconnected' :
                      emailSettings.brevo_connection_status === 'not_configured' ? 'Not Configured' :
                      'Error'
                    }
                  </div>
                </div>
              </div>
            </div>

            {/* Configuration Form */}
            <div className="space-y-6">
              <h4 className="text-lg font-semibold text-gray-900">Update Configuration</h4>

              {/* Email Service Provider */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Email Service Provider
                </label>
                <div className="space-y-2">
                  <label className="flex items-center">
                    <input
                      type="radio"
                      name="provider"
                      value="openai"
                      checked={formData.provider === 'openai'}
                      onChange={(e) => setFormData({...formData, provider: e.target.value})}
                      className="mr-3 text-blue-600"
                    />
                    <span className="text-gray-700">OpenAI (GPT-based email generation)</span>
                  </label>
                  <label className="flex items-center">
                    <input
                      type="radio"
                      name="provider"
                      value="mailchimp"
                      checked={formData.provider === 'mailchimp'}
                      onChange={(e) => setFormData({...formData, provider: e.target.value})}
                      className="mr-3 text-blue-600"
                    />
                    <span className="text-gray-700">Mailchimp Transactional (Professional email service)</span>
                  </label>
                  <label className="flex items-center">
                    <input
                      type="radio"
                      name="provider"
                      value="brevo"
                      checked={formData.provider === 'brevo'}
                      onChange={(e) => setFormData({...formData, provider: e.target.value})}
                      className="mr-3 text-blue-600"
                    />
                    <span className="text-gray-700">Brevo (SendinBlue) (High-deliverability email service)</span>
                  </label>
                </div>
              </div>

              {/* OpenAI Configuration */}
              <div className="bg-blue-50 p-4 rounded-lg">
                <h5 className="font-semibold text-blue-900 mb-3">🤖 OpenAI Configuration</h5>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    OpenAI API Key
                  </label>
                  <input
                    type="password"
                    value={formData.openai_api_key}
                    onChange={(e) => setFormData({...formData, openai_api_key: e.target.value})}
                    placeholder="sk-proj-..."
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  />
                  <p className="text-xs text-gray-600 mt-1">
                    Leave empty to keep existing key. Get your API key from <a href="https://platform.openai.com/api-keys" target="_blank" rel="noopener noreferrer" className="text-blue-600 underline">OpenAI Platform</a>
                  </p>
                </div>
              </div>

              {/* Mailchimp Configuration */}
              <div className="bg-yellow-50 p-4 rounded-lg">
                <h5 className="font-semibold text-yellow-900 mb-3">📮 Mailchimp Transactional Configuration</h5>
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Mailchimp API Key
                    </label>
                    <input
                      type="password"
                      value={formData.mailchimp_api_key}
                      onChange={(e) => setFormData({...formData, mailchimp_api_key: e.target.value})}
                      placeholder="md-xxxxxxxxxxxxxxxx"
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-yellow-500 focus:border-yellow-500"
                    />
                    <p className="text-xs text-gray-600 mt-1">
                      Leave empty to keep existing key. Get your API key from <a href="https://mailchimp.com/developer/transactional/guides/quick-start/" target="_blank" rel="noopener noreferrer" className="text-yellow-600 underline">Mailchimp Transactional</a>
                    </p>
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      From Email Address
                    </label>
                    <input
                      type="email"
                      value={formData.mailchimp_from_email}
                      onChange={(e) => setFormData({...formData, mailchimp_from_email: e.target.value})}
                      placeholder="noreply@yourdomain.com"
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-yellow-500 focus:border-yellow-500"
                    />
                    <p className="text-xs text-gray-600 mt-1">
                      Must be a verified domain in your Mailchimp account
                    </p>
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      From Name
                    </label>
                    <input
                      type="text"
                      value={formData.mailchimp_from_name}
                      onChange={(e) => setFormData({...formData, mailchimp_from_name: e.target.value})}
                      placeholder="TaskFlow Pro"
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-yellow-500 focus:border-yellow-500"
                    />
                  </div>
                </div>
              </div>

              {/* Brevo Configuration */}
              <div className="bg-green-50 p-4 rounded-lg">
                <h5 className="font-semibold text-green-900 mb-3">📬 Brevo (SendinBlue) Configuration</h5>
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Brevo API Key
                    </label>
                    <input
                      type="password"
                      value={formData.brevo_api_key}
                      onChange={(e) => setFormData({...formData, brevo_api_key: e.target.value})}
                      placeholder="xkeysib-xxxxxxxxxxxxxxxx"
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500"
                    />
                    <p className="text-xs text-gray-600 mt-1">
                      Leave empty to keep existing key. Get your API key from <a href="https://app.brevo.com/settings/keys/api" target="_blank" rel="noopener noreferrer" className="text-green-600 underline">Brevo Dashboard</a>
                    </p>
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      From Email Address
                    </label>
                    <input
                      type="email"
                      value={formData.brevo_from_email}
                      onChange={(e) => setFormData({...formData, brevo_from_email: e.target.value})}
                      placeholder="noreply@yourdomain.com"
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500"
                    />
                    <p className="text-xs text-gray-600 mt-1">
                      Must be a verified email address in your Brevo account
                    </p>
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      From Name
                    </label>
                    <input
                      type="text"
                      value={formData.brevo_from_name}
                      onChange={(e) => setFormData({...formData, brevo_from_name: e.target.value})}
                      placeholder="TaskFlow Pro"
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500"
                    />
                  </div>
                </div>
              </div>

              {/* Action Buttons */}
              <div className="flex flex-col sm:flex-row gap-3 pt-4">
                <button
                  onClick={handleSaveSettings}
                  disabled={saving}
                  className="flex-1 px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl hover:from-blue-700 hover:to-purple-700 font-semibold transition duration-200 shadow-lg hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {saving ? (
                    <div className="flex items-center justify-center">
                      <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                      Saving...
                    </div>
                  ) : (
                    '💾 Save Settings'
                  )}
                </button>
                
                <button
                  onClick={handleTestEmail}
                  disabled={testing || (!emailSettings.openai_configured && emailSettings.mailchimp_connection_status !== 'connected' && emailSettings.brevo_connection_status !== 'connected')}
                  className="flex-1 px-6 py-3 bg-gradient-to-r from-green-600 to-teal-600 text-white rounded-xl hover:from-green-700 hover:to-teal-700 font-semibold transition duration-200 shadow-lg hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {testing ? (
                    <div className="flex items-center justify-center">
                      <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                      Testing...
                    </div>
                  ) : (
                    '🧪 Test Email Service'
                  )}
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Information Panel */}
        <div className="mt-8 bg-blue-50 border border-blue-200 rounded-xl p-6">
          <h4 className="font-semibold text-blue-900 mb-3">ℹ️ About Email Services</h4>
          <div className="text-sm text-blue-800 space-y-2">
            <p><strong>OpenAI Service:</strong> Uses GPT models to generate and send emails. Requires valid OpenAI API key with credits.</p>
            <p><strong>Mailchimp Transactional:</strong> Professional email service with high deliverability, tracking, and analytics. Requires verified domain.</p>
            <p><strong>Brevo (SendinBlue):</strong> High-deliverability email service with excellent inbox placement and detailed analytics. Requires verified email address.</p>
            <p><strong>Recommendation:</strong> Use Brevo or Mailchimp for production environments and OpenAI for development/testing.</p>
          </div>
        </div>
      </div>
    </div>
  );
};

// Main App Component
function App() {
  const [user, setUser] = useState(null);
  const [currentView, setCurrentView] = useState('dashboard');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('token');
    const savedUser = localStorage.getItem('user');
    
    if (token && savedUser) {
      try {
        setUser(JSON.parse(savedUser));
      } catch (error) {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
      }
    }
    setLoading(false);
  }, []);

  const handleLogin = (userData) => {
    setUser(userData);
  };

  const handleProfileUpdate = (updatedUser) => {
    setUser(updatedUser);
  };

  const renderView = () => {
    switch (currentView) {
      case 'profile':
        return <ProfileView user={user} onProfileUpdate={handleProfileUpdate} />;
      case 'users':
        return user.role === 'admin' ? <UsersView user={user} /> : <Dashboard user={user} />;
      case 'projects':
        return <ProjectsView user={user} />;
      case 'tasks':
        return <TasksView user={user} />;
      case 'analytics':
        return <AnalyticsView user={user} />;
      case 'settings':
        return <SettingsView user={user} />;
      default:
        return <Dashboard user={user} />;
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <div className="text-lg text-gray-600">Initializing TaskFlow Pro...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="App">
      <BrowserRouter>
        {user ? (
          <div>
            <Navigation 
              user={user} 
              currentView={currentView} 
              onViewChange={setCurrentView} 
            />
            {renderView()}
          </div>
        ) : (
          <Routes>
            <Route path="*" element={<Login onLogin={handleLogin} />} />
          </Routes>
        )}
      </BrowserRouter>
    </div>
  );
}

export default App;