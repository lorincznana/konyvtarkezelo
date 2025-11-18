import os
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from models import db, Author, Book, User, Role, Category, Comment
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
app = Flask(__name__)


load_dotenv()

app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')

app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///../instance/library.db"

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'



#decorator
def roles_required(*roles):
    def wrapper(func): #csomagolás hogy ellenőrizzük a felhasználót
        @wraps(func)    #metaadat megőrzés
        def decorated_func(*args, **kwargs):
            if not current_user.is_authenticated:
                flash("Jelentkezz be a továbbiakhoz.", "warning")
                return redirect(url_for('login'))
            if not current_user.role or current_user.role.name not in [r for r in roles]:
                flash("Nincs jogosultságod ehhez.", "warning")
                return redirect(url_for('index'))
            return func(*args, **kwargs)
        return decorated_func
    return wrapper



#főoldal
@app.route('/')
def index():
    return render_template('index.html')


#login/register dolgai
@login_manager.user_loader  #flask
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        if User.query.filter_by(username=username).first():
            return "A felhasználónév már foglalt."
        if User.query.filter_by(email=email).first():
            return "Ezzel az email-el már regisztráltak."

        user_role=Role.query.filter_by(name="User").first()

        new_user = User(
            username=username,
            email=email,
            password=generate_password_hash(password),  #hash, digitális aláírás itt
            role=user_role
        )
        db.session.add(new_user)
        db.session.commit()

        flash("Sikeres regisztráció!", "success")
        return redirect(url_for('index'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = User.query.filter_by(username=username).first()

        if not user or not check_password_hash(user.password, password):    #tárolt hash-t összehasonlít mostani hash-el
            return "Hibás felhasználónév vagy jelszó!"

        login_user(user)
        return redirect(url_for('index'))

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))



#authors dolgai
@app.route('/authors')
@login_required
def list_authors():
    authors = Author.query.all()
    return render_template('authors.html', authors=authors)


@app.route('/authors/new', methods=['GET', 'POST'])
@login_required
@roles_required('admin', 'librarian')
def new_author():
    if request.method == 'POST':
        name = request.form['name']
        bio = request.form['bio']
        author = Author(name=name, bio=bio)
        db.session.add(author)
        db.session.commit()
        return redirect(url_for('list_authors'))
    return render_template('author_form.html', author=None)


@app.route('/authors/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@roles_required('admin', 'librarian')
def edit_author(id):
    author = Author.query.get_or_404(id)
    if request.method == 'POST':
        author.name = request.form['name']
        author.bio = request.form['bio']
        db.session.commit()
        return redirect(url_for('list_authors'))
    return render_template('author_form.html', author=author)

@app.route('/authors/delete/<int:id>')
@login_required
@roles_required('admin', 'librarian')
def delete_author(id):
    author = Author.query.get_or_404(id)
    db.session.delete(author)
    db.session.commit()
    return redirect(url_for('list_authors'))



#books dolgai
@app.route('/books')
@login_required
def list_books():
    books = Book.query.all()
    return render_template('books.html', books=books)




@app.route('/authors/<int:author_id>/books')
@login_required
def books_by_author(author_id):
    author = Author.query.get_or_404(author_id)
    return render_template('books_by_author.html', author=author)


@app.route('/books/new', methods=['GET', 'POST'])
@login_required
@roles_required('admin', 'librarian')
def new_book():
    if request.method == 'POST':
        title = request.form['title']
        isbn = request.form['isbn']
        published_year = request.form['published_year']
        available_copies = request.form['available_copies']
        author_name = request.form['author'].strip()
        category_name = request.form['category'].strip()


        author = Author.query.filter_by(name=author_name).first()
        if not author and author_name:
            author = Author(name=author_name)
            db.session.add(author)
            db.session.commit()


        category = Category.query.filter_by(name=category_name).first()
        if not category and category_name:
            new_category = Category(name=category_name)
            db.session.add(new_category)
            db.session.commit()
            category = new_category


        book = Book(
            title=title,
            isbn=isbn,
            published_year=published_year,
            available_copies=available_copies,
            author_id=author.id if author else None,
            category_id=category.id if category else None
        )

        db.session.add(book)
        db.session.commit()
        flash("Könyv hozzáadva.", "success")
        return redirect(url_for('list_books'))

    return render_template('book_form.html')

@app.route('/books/edit/<int:book_id>', methods=['GET', 'POST'])
@login_required
@roles_required('admin', 'librarian')
def edit_book(book_id):
    book = Book.query.get_or_404(book_id)
    authors = Author.query.all()
    categories = Category.query.all()

    if request.method == 'POST':
        title = request.form['title']
        isbn = request.form['isbn']
        published_year = request.form['published_year']
        available_copies = request.form['available_copies']
        author_name = request.form['author'].strip()
        category_name = request.form['category'].strip()


        author = Author.query.filter_by(name=author_name).first()
        if not author and author_name:
            author = Author(name=author_name)
            db.session.add(author)
            db.session.commit()

        category = Category.query.filter_by(name=category_name).first()
        if not category and category_name:
            category = Category(name=category_name)
            db.session.add(category)
            db.session.commit()

        book.title = title
        book.isbn = isbn
        book.published_year = published_year
        book.available_copies = available_copies

        book.author_id = author.id if author else None
        book.category_id = category.id if category else None

        flash('A könyv adatai frissítve lettek.', 'success')
        db.session.commit()
        return redirect(url_for('list_books'))

    return render_template('book_form.html', book=book)

@app.route('/books/delete/<int:book_id>')
@login_required
@roles_required('admin', 'librarian')
def delete_book(book_id):
    book = Book.query.get_or_404(book_id)
    db.session.delete(book)
    db.session.commit()
    return redirect(url_for('list_books'))



#kommentek

@app.route('/books/<int:book_id>', methods=['GET', 'POST'])
@login_required
def add_comment(book_id):

    comment = request.form.get('comment')


    if not comment or not comment.strip():
        flash("Nem maradhat üres.", "warning")
        book = Book.query.get_or_404(book_id)
        return redirect("books_by_author.html", author_id = book.author_id)

    new_comment = Comment(
        user_id = current_user.id,
        book_id = book_id,
        comment = comment
    )

    db.session.add(new_comment)
    db.session.commit()


    book = Book.query.get_or_404(book_id)


    return redirect(url_for('books_by_author', author_id = book.author_id))


@app.route('/comments/<int:comment_id>/delete', methods=['POST'])
@login_required
def delete_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)

    book = Book.query.get_or_404(comment.book_id)

    db.session.delete(comment)
    db.session.commit()
    flash("A hozzászólást törölted.", "success")

    return redirect(url_for('books_by_author', author_id=book.author_id))




if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
