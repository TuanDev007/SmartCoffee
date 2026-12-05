import {createRoot} from 'react-dom/client';
import Dashboard from './pages/Dashboard.jsx';
import './styles/reset.css';
import './styles/tokens.css';
import './styles/global.css';
createRoot(document.getElementById('moki')).render(<Dashboard/>);
