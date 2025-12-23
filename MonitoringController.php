<?php
namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;

class MonitoringController extends Controller
{
    private $pythonApiUrl = 'http://localhost:5000/api';
    
    public function index()
    {
        return view('home');
    }
    
    public function monitoring()
    {
        return view('monitoring');
    }
    
    public function history()
    {
        try {
            $response = Http::get($this->pythonApiUrl . '/get-history');
            $data = $response->json();
            
            return view('history', ['events' => $data['events'] ?? []]);
        } catch (\Exception $e) {
            return view('history', ['events' => [], 'error' => $e->getMessage()]);
        }
    }
    
    public function settings()
    {
        return view('settings');
    }
}