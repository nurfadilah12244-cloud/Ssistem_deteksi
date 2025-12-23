<?php
use Illuminate\Support\Facades\Route;
use App\Http\Controllers\MonitoringController;

Route::get('/', [MonitoringController::class, 'index'])->name('home');
Route::get('/monitoring', [MonitoringController::class, 'monitoring'])->name('monitoring');
Route::get('/history', [MonitoringController::class, 'history'])->name('history');
Route::get('/settings', [MonitoringController::class, 'settings'])->name('settings');