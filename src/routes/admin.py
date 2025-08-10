from flask import Blueprint, request, jsonify
from src.models.user import db, User, ContentGeneration, CreditTransaction, AdminUser
import hashlib
from datetime import datetime
from functools import wraps

admin_bp = Blueprint('admin', __name__)

# Admin key for authentication
ADMIN_KEY = "0f5db72a966a8d5f7ebae96c6a1e2cc574c2bf926c62dc4526bd43df1c0f42eb"

def verify_admin_key(f):
    """Decorator to verify admin key"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        admin_key = request.headers.get('X-Admin-Key') or request.json.get('admin_key') if request.json else None
        
        if not admin_key or admin_key != ADMIN_KEY:
            return jsonify({'error': 'Invalid admin key'}), 401
        
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/stats', methods=['GET'])
@verify_admin_key
def get_platform_stats():
    """Get platform statistics"""
    try:
        # User statistics
        total_users = User.query.count()
        active_users = User.query.filter(User.total_content_generated > 0).count()
        new_users_today = User.query.filter(
            User.created_at >= datetime.utcnow().date()
        ).count()
        
        # Content statistics
        total_content = ContentGeneration.query.count()
        content_today = ContentGeneration.query.filter(
            ContentGeneration.created_at >= datetime.utcnow().date()
        ).count()
        
        # Credit statistics
        total_credits_used = db.session.query(
            db.func.sum(CreditTransaction.amount)
        ).filter(CreditTransaction.amount < 0).scalar() or 0
        
        total_credits_granted = db.session.query(
            db.func.sum(CreditTransaction.amount)
        ).filter(CreditTransaction.amount > 0).scalar() or 0
        
        # Content type breakdown
        content_types = db.session.query(
            ContentGeneration.content_type,
            db.func.count(ContentGeneration.id)
        ).group_by(ContentGeneration.content_type).all()
        
        # Average quality scores
        avg_quality = db.session.query(
            db.func.avg(ContentGeneration.quality_score)
        ).scalar() or 0
        
        avg_seo = db.session.query(
            db.func.avg(ContentGeneration.seo_score)
        ).scalar() or 0
        
        return jsonify({
            'user_stats': {
                'total_users': total_users,
                'active_users': active_users,
                'new_users_today': new_users_today,
                'activation_rate': round((active_users / total_users * 100) if total_users > 0 else 0, 2)
            },
            'content_stats': {
                'total_content_generated': total_content,
                'content_generated_today': content_today,
                'average_quality_score': round(avg_quality, 2),
                'average_seo_score': round(avg_seo, 2)
            },
            'credit_stats': {
                'total_credits_used': abs(total_credits_used),
                'total_credits_granted': total_credits_granted,
                'net_credits': total_credits_granted + total_credits_used
            },
            'content_type_breakdown': [
                {'type': ct[0], 'count': ct[1]} for ct in content_types
            ]
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/users', methods=['GET'])
@verify_admin_key
def get_all_users():
    """Get all users with pagination"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        search = request.args.get('search', '')
        
        query = User.query
        
        if search:
            query = query.filter(User.email.contains(search))
        
        users = query.order_by(User.created_at.desc())\
            .paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'users': [user.to_dict() for user in users.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': users.total,
                'pages': users.pages
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/users/<int:user_id>/credits', methods=['POST'])
@verify_admin_key
def adjust_user_credits(user_id):
    """Adjust user credits"""
    try:
        data = request.get_json()
        amount = data.get('amount')
        description = data.get('description', 'Admin adjustment')
        admin_user = data.get('admin_user', 'System Admin')
        
        if amount is None:
            return jsonify({'error': 'Amount is required'}), 400
        
        user = User.query.get_or_404(user_id)
        
        # Update user credits
        user.credits += amount
        
        # Create transaction record
        transaction = CreditTransaction(
            user_id=user.id,
            transaction_type='grant' if amount > 0 else 'adjustment',
            amount=amount,
            description=description,
            admin_user=admin_user
        )
        
        db.session.add(transaction)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'user': user.to_dict(),
            'transaction': transaction.to_dict()
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/users/<email>/credits/bulk', methods=['POST'])
@verify_admin_key
def bulk_add_credits():
    """Add credits to user by email"""
    try:
        data = request.get_json()
        email = data.get('email')
        amount = data.get('amount')
        description = data.get('description', 'Admin bulk credit grant')
        admin_user = data.get('admin_user', 'System Admin')
        
        if not email or amount is None:
            return jsonify({'error': 'Email and amount are required'}), 400
        
        user = User.query.filter_by(email=email).first()
        if not user:
            # Create new user if doesn't exist
            user = User(email=email, credits=15)  # Start with default credits
            db.session.add(user)
            db.session.flush()  # Get user ID
        
        # Add credits
        user.credits += amount
        
        # Create transaction record
        transaction = CreditTransaction(
            user_id=user.id,
            transaction_type='grant',
            amount=amount,
            description=description,
            admin_user=admin_user
        )
        
        db.session.add(transaction)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'user': user.to_dict(),
            'transaction': transaction.to_dict()
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/content/recent', methods=['GET'])
@verify_admin_key
def get_recent_content():
    """Get recent content generations"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        content = ContentGeneration.query\
            .join(User)\
            .order_by(ContentGeneration.created_at.desc())\
            .paginate(page=page, per_page=per_page, error_out=False)
        
        content_list = []
        for item in content.items:
            content_dict = item.to_dict()
            content_dict['user_email'] = item.user.email
            content_list.append(content_dict)
        
        return jsonify({
            'content': content_list,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': content.total,
                'pages': content.pages
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/analytics/usage', methods=['GET'])
@verify_admin_key
def get_usage_analytics():
    """Get detailed usage analytics"""
    try:
        # Daily content generation for last 30 days
        from sqlalchemy import func, text
        
        daily_content = db.session.query(
            func.date(ContentGeneration.created_at).label('date'),
            func.count(ContentGeneration.id).label('count')
        ).filter(
            ContentGeneration.created_at >= text("date('now', '-30 days')")
        ).group_by(
            func.date(ContentGeneration.created_at)
        ).all()
        
        # Top users by content generation
        top_users = db.session.query(
            User.email,
            func.count(ContentGeneration.id).label('content_count'),
            func.sum(ContentGeneration.credits_used).label('credits_used')
        ).join(ContentGeneration)\
        .group_by(User.id)\
        .order_by(func.count(ContentGeneration.id).desc())\
        .limit(10).all()
        
        # Content type performance
        content_performance = db.session.query(
            ContentGeneration.content_type,
            func.count(ContentGeneration.id).label('count'),
            func.avg(ContentGeneration.quality_score).label('avg_quality'),
            func.avg(ContentGeneration.seo_score).label('avg_seo'),
            func.avg(ContentGeneration.word_count).label('avg_words')
        ).group_by(ContentGeneration.content_type).all()
        
        return jsonify({
            'daily_content': [
                {'date': str(item[0]), 'count': item[1]} for item in daily_content
            ],
            'top_users': [
                {
                    'email': item[0],
                    'content_count': item[1],
                    'credits_used': item[2]
                } for item in top_users
            ],
            'content_performance': [
                {
                    'content_type': item[0],
                    'count': item[1],
                    'avg_quality_score': round(item[2] or 0, 2),
                    'avg_seo_score': round(item[3] or 0, 2),
                    'avg_word_count': round(item[4] or 0, 0)
                } for item in content_performance
            ]
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin_bp.route('/system/health', methods=['GET'])
@verify_admin_key
def system_health():
    """Get system health status"""
    try:
        # Database connectivity test
        db_status = 'healthy'
        try:
            db.session.execute('SELECT 1')
        except:
            db_status = 'error'
        
        # Get system metrics
        total_users = User.query.count()
        total_content = ContentGeneration.query.count()
        
        # Recent activity (last 24 hours)
        recent_content = ContentGeneration.query.filter(
            ContentGeneration.created_at >= text("datetime('now', '-1 day')")
        ).count()
        
        recent_users = User.query.filter(
            User.created_at >= text("datetime('now', '-1 day')")
        ).count()
        
        return jsonify({
            'status': 'healthy' if db_status == 'healthy' else 'degraded',
            'database': db_status,
            'metrics': {
                'total_users': total_users,
                'total_content_generated': total_content,
                'content_last_24h': recent_content,
                'new_users_last_24h': recent_users
            },
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.utcnow().isoformat()
        }), 500

