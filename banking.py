
class BankAccount:
    # Constructor
    def __init__(self, account_number, account_holder, balance=0):
        self.__account_number = account_number
        self.__account_holder = account_holder

        if balance < 0:
            raise ValueError("Initial balance cannot be negative.")

        self.__balance = balance

    # Getter and setter for account number
    def get_account_number(self):
        return self.__account_number

    def set_account_number(self, account_number):
        self.__account_number = account_number

    # Getter and setter for account holder
    def get_account_holder(self):
        return self.__account_holder

    def set_account_holder(self, account_holder):
        self.__account_holder = account_holder

    # Getter and setter for balance
    def get_balance(self):
        return self.__balance

    def set_balance(self, balance):
        if balance < 0:
            print("Error: Balance cannot be negative.")
        else:
            self.__balance = balance

    # Deposit method using default arguments
    def deposit(self, amount, bonus=0):
        total_amount = amount + bonus

        if total_amount <= 0:
            print("Invalid deposit amount.")
        else:
            self.__balance += total_amount
            print(f"Deposited Rs. {total_amount}")

    # Withdraw method
    def withdraw(self, amount):
        if amount <= 0:
            print("Invalid withdrawal amount.")
        elif amount > self.__balance:
            print("Insufficient balance.")
        else:
            self.__balance -= amount
            print(f"Withdrawn Rs. {amount}")

    # Operator overloading: + (Combined balance)
    def __add__(self, other):
        return self.__balance + other.__balance

    # Operator overloading: == (Compare account numbers)
    def __eq__(self, other):
        return self.__account_number == other.__account_number

    # Operator overloading: > (Compare balances)
    def __gt__(self, other):
        return self.__balance > other.__balance

    # Display account details
    def __str__(self):
        return (
            f"Account Number: {self.__account_number}\n"
            f"Account Holder: {self.__account_holder}\n"
            f"Balance: Rs. {self.__balance}"
        )


# Main Program
try:
    # Creating two BankAccount objects
    account1 = BankAccount("ACC101", "Rahul", 10000)
    account2 = BankAccount("ACC102", "Ananya", 15000)

    print("----- ACCOUNT DETAILS -----")
    print(account1)
    print()
    print(account2)

    # Demonstrating encapsulation using getters
    print("\n----- GETTER METHODS -----")
    print("Account Holder:", account1.get_account_holder())
    print("Account Number:", account1.get_account_number())
    print("Balance:", account1.get_balance())

    # Demonstrating setter method
    print("\n----- SETTER METHOD -----")
    account1.set_balance(12000)
    print("Updated Balance:", account1.get_balance())

    # Demonstrating deposit method
    print("\n----- DEPOSIT OPERATIONS -----")
    account1.deposit(2000)
    account1.deposit(1000, 500)

    # Demonstrating withdrawal
    print("\n----- WITHDRAWAL OPERATIONS -----")
    account1.withdraw(3000)
    account1.withdraw(50000)

    # Demonstrating operator overloading
    print("\n----- OPERATOR OVERLOADING -----")

    print("Combined Balance (+): Rs.", account1 + account2)

    print("Same Account Number (==):", account1 == account2)

    print("Account1 Balance > Account2 Balance:",
          account1 > account2)

    # Demonstrating negative balance validation
    print("\n----- BALANCE VALIDATION -----")
    account1.set_balance(-500)

    # Final account details
    print("\n----- FINAL ACCOUNT DETAILS -----")
    print(account1)
    print()
    print(account2)

except ValueError as e:
    print("Error:", e)
