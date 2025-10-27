from flask import Blueprint, render_template, url_for, flash, redirect, request, current_app
from flask_login import login_required, current_user
import stripe
from datetime import datetime, timedelta
from models import StoragePlan, User
from extensions import db

payments_bp = Blueprint('payments', __name__)

@payments_bp.route('/create-checkout-session/<int:plan_id>', methods=['POST'])
@login_required
def create_checkout_session(plan_id):
    plan = StoragePlan.query.get_or_404(plan_id)

    stripe.api_key = current_app.config['STRIPE_SECRET_KEY']

    try:
        checkout_session = stripe.checkout.Session.create(
            line_items=[
                {
                    'price_data': {
                        'currency': 'inr',
                        'product_data': {
                            'name': plan.name,
                        },
                        'unit_amount': int(plan.price * 100),  # Price in cents
                    },
                    'quantity': 1,
                }
            ],
            mode='payment',
            success_url=url_for('payments.checkout_success', _external=True) + '?session_id={CHECKOUT_SESSION_ID}',
            cancel_url=url_for('payments.checkout_cancel', _external=True),
            metadata={
                'user_id': current_user.id,
                'plan_id': plan.id
            }
        )
        return redirect(checkout_session.url, code=303)
    except Exception as e:
        flash(f'Error creating checkout session: {str(e)}', 'danger')
        return redirect(url_for('index')) # Redirect to a suitable error page or back to plans

@payments_bp.route('/checkout-success')
@login_required
def checkout_success():
    session_id = request.args.get('session_id')
    stripe.api_key = current_app.config['STRIPE_SECRET_KEY']

    try:
        session = stripe.checkout.Session.retrieve(session_id)
        if session.payment_status == 'paid':
            user_id = session.metadata.get('user_id')
            plan_id = session.metadata.get('plan_id')

            user = User.query.get(user_id)
            plan = StoragePlan.query.get(plan_id)

            if user and plan:
                user.plan_id = plan.id
                user.plan_start_date = datetime.utcnow()
                user.plan_end_date = datetime.utcnow() + timedelta(days=plan.duration_days)
                user.storage_limit = plan.storage_limit_gb * (1024**3) # Convert GB to bytes
                db.session.commit()
                flash(f'Successfully upgraded to {plan.name} plan!', 'success')
            else:
                flash('User or plan not found after successful payment.', 'danger')
        else:
            flash('Payment not successful.', 'warning')
    except Exception as e:
        flash(f'Error processing successful checkout: {str(e)}', 'danger')
    
    return redirect(url_for('auth.profile'))

@payments_bp.route('/checkout-cancel')
@login_required
def checkout_cancel():
    flash('Payment cancelled.', 'info')
    return redirect(url_for('auth.profile'))

# Stripe Webhook for asynchronous event handling
@payments_bp.route('/stripe-webhook', methods=['POST'])
def stripe_webhook():
    payload = request.get_data()
    sig_header = request.headers.get('stripe-signature')
    endpoint_secret = current_app.config['STRIPE_WEBHOOK_SECRET'] # You'll need to add this to your config

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, endpoint_secret
        )
    except ValueError as e:
        # Invalid payload
        return 'Invalid payload', 400
    except stripe.error.SignatureVerificationError as e:
        # Invalid signature
        return 'Invalid signature', 400

    # Handle the event
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        # Fulfill the purchase... (same logic as checkout_success but without current_user)
        user_id = session.metadata.get('user_id')
        plan_id = session.metadata.get('plan_id')

        user = User.query.get(user_id)
        plan = StoragePlan.query.get(plan_id)

        if user and plan:
            user.plan_id = plan.id
            user.plan_start_date = datetime.utcnow()
            user.plan_end_date = datetime.utcnow() + timedelta(days=plan.duration_days)
            user.storage_limit = plan.storage_limit_gb * (1024**3) # Convert GB to bytes
            db.session.commit()
            # Consider adding audit log here
        else:
            current_app.logger.error(f'Webhook: User {user_id} or plan {plan_id} not found.')

    return 'OK', 200